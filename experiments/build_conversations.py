"""Build synthetic complex expense notes. No learned model is used to assign labels."""
import argparse
import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path

from experiments.build_lebanon import OUT as V2, TIMES, catalog
from src.scenario_generation import LANGUAGES, SPLITS, digest
from src.text_processing import clean_text

OUT = Path("data/scaled/conversations_v3")
ITEMS = Path("data/conversation_items.txt")
SEED = 3181226
# Counts per monolingual file and per mixed file, respectively.
QUOTAS = {
    "long_context": (45000, 30000), "negation": (30000, 15000),
    "correction": (30000, 15000), "shared_verb": (35000, 20000),
    "same_category": (20000, 20000), "code_switch": (0, 75000),
    "simulated_asr": (15000, 15000), "personal_share": (12500, 5000),
    "no_expense": (12500, 5000),
}
BANDS = {
    "s": ([2,3,4,5,6,7,8,9,10,12,15], [100,150,200,250,300,350,400,450,500,750]),
    "m": ([10,12,15,18,20,25,30,35,40,45,50], [500,750,900,1000,1200,1500,2000,2500]),
    "l": ([30,40,50,60,70,75,80,90,100,120,150], [2000,3000,4000,5000,6000,7000]),
    "x": ([150,200,250,300,350,400,500,600,700,800], [10000,15000,20000,30000,40000]),
}
NUMBERS = {
    2:("two","تنين"),3:("three","تلاتة"),4:("four","أربعة"),5:("five","خمسة"),
    6:("six","ستة"),7:("seven","سبعة"),8:("eight","تمانية"),9:("nine","تسعة"),
    10:("ten","عشرة"),12:("twelve","تنعش"),15:("fifteen","خمسطعش"),
    20:("twenty","عشرين"),25:("twenty five","خمسة وعشرين"),30:("thirty","تلاتين"),
    40:("forty","أربعين"),50:("fifty","خمسين"),100:("a hundred","مية"),
}
AR_NUM = str.maketrans("0123456789","٠١٢٣٤٥٦٧٨٩")
# Columns are independent language variants. Mix these with local settings and times.
PLACES = ("Hamra|Jounieh|Tripoli|Saida|Beirut|Zahle|Aley|Byblos|Tyre|Achrafieh|Batroun|Baalbek|Verdun|the village",
          "بالحمرا|بجونية|بطرابلس|بصيدا|ببيروت|بزحلة|بعاليه|بجبيل|بصور|بالأشرفية|بالبترون|ببعلبك|بفردان|بالضيعة")
BACKDROP = (
    "I was waiting outside the hospital for a friend who was finishing a shift|my sister had a job interview near the supermarket and asked me to come along|we were trying to find the clinic before the doctor went home|I walked past the cinema on the way to pick up my cousin|I went to meet my brother outside the university after his last class|I helped a friend move some boxes from the office to the car|we stopped near the pharmacy to ask for directions to the old market|I had to wait for the bus right next to the bakery|I sat outside the restaurant while my friends finished their lunch|I was looking for a new phone in the window of the shop near work|we were waiting for the rain to stop near the entrance to the mall|I went to visit my aunt who lives right behind the train station",
    "كنت ناطر رفيقي حد المستشفى ليخلص شغله ونرجع سوا عالبيت|كان عند أختي مقابلة شغل حد السوبرماركت وطلبت مني روح معها|كنا عم نفتش عالعيادة قبل ما يفل الحكيم ويروح عالبيت|مرقت من قدام السينما وأنا رايحة جيب ابن خالتي من شغله|رحت لاقي خيي قدام الجامعة بعد ما خلص آخر محاضرة عنده|كنت عم ساعد رفيقتي تنقل شوية غراض من المكتب عالسيارة|وقفنا حد الصيدلية لنسأل كيف منوصل عالسوق القديم من هونيك|ضليت ناطرة الباص حد الفرن اللي عالزاوية أكتر من نص ساعة|قعدت برا المطعم تا يخلصوا رفقاتي غدا ونرجع كلنا سوا|كنت عم اتفرج عالتلفونات بواجهة المحل اللي حد الشغل|نطرنا حد مدخل المول شوي لحتى توقف الدني عن الشتي|رحت زور خالتي اللي ساكنة ورا محطة القطار عالطريق القديمة")
RECALL = (
    "I forgot to open the app until I got home so let me put this in now|I just found the receipt in my bag and remembered what I spent|I want to write this down before I forget about it again|I checked my wallet twice because I couldn't remember where the money went|I was in a rush and didn't have time to log this on the spot|I had to look through the notes on my phone to remember the amount|I almost left this out of the list I keep for the week|I finally remembered what the charge on my account was for|I need to keep track of what came out of my own pocket|I promised myself I'd keep a better record of my spending this month",
    "ونسيت افتح التطبيق لحتى رجعت عالبيت فخليني سجل هلق قبل ما انسى|ولقيت الوصل بالشنطة وتذكرت شو كان المبلغ اللي طلع من جيبتي|وبدي اكتب هالشغلة عندي قبل ما ارجع انساها متل كل مرة|ورجعت فتشت بجزداني مرتين لأنو ما تذكرت وين راحوا المصاري|وما كان عندي وقت افتح التلفون وسجل شو صرفت بهديك اللحظة|وضليت فتش بالملاحظات عالتلفون لحتى تذكرت قديش كان المبلغ بالضبط|وكنت رح انسى حط هالمصروف عاللستة اللي بعملها آخر كل أسبوع|وهلق تذكرت شو كانت هالدفعة اللي مبينة عندي عالحساب من وقتها|وبدي اعرف قديش عم يطلع من جيبتي كل يوم بهالفترة|ووعدت حالي هالشهر اكتب كل شي بصرفه حتى لو كان مبلغ صغير")
# An ASR-like substitution is paired with a clean transcript. No audio is implied.
CONFUSIONS = {
    "taxi": (("a taxi","a tax see"),("تاكسي","تاك سي")),
    "mobile_topup": (("phone credit","phone Reddit"),("تشريج ألفا","تشريج الفا")),
    "generator": (("the power bill for the generator","the power bill for the general later"),("اشتراك الموتور","اشتراك المطور")),
    "dining": (("dinner","diner"),("العشا","العشى")),
    "parking": (("parking","barking"),("باركينغ","بار كينغ")),
    "cinema": (("cinema tickets","cinema thickets"),("السينما","السين ما")),
    "sandwich": (("a falafel wrap","a falafel rap"),("شاورما","شاور ما")),
    "fuel": (("petrol","patrol"),("بنزين","بن زين")),
    "bakery": (("a loaf of bread","a loaf of bred"),("منقوشة","من قوشة")),
    "streaming": (("Netflix","net flicks"),("نتفلكس","نت فلكس")),
    "notebooks": (("stationery","stationary"),("دفاتر","دفا تر")),
    "shared_taxi": (("a shared taxi","a shared tax see"),("سرفيس","سير فيس")),
    "coffee": (("a latte","a lot eh"),("قهوة","قوه")),
    "electricity": (("the power bill","the power build"),("فاتورة الكهربا","فاتورة الكهربة")),
    "prescription": (("my meds","my beds"),("الدوا","الدواء")),
}

def lexicon():
    by_key = {c["concept_id"].split(":")[1]: c for c in catalog()}
    result = {}
    for line in ITEMS.read_text(encoding="utf-8-sig").splitlines():
        if not line or line.startswith("#"):
            continue
        key, band, en, ar = line.split("|")
        c = by_key[key]
        if key in result or band not in BANDS:
            raise ValueError(key)
        result[key] = dict(id=c["concept_id"], category=c["category"], split=c["split"],
                           band=band, forms=(en.split(";"),ar.split(";")))
    return result


def money(num, code, ar, r):
    if code == "LBP":
        options = ([f"{num:,} ليرة",f"{num} ليرة",f"{num//1000} ألف ليرة"] if ar else
                   [f"{num:,} LBP", f"{num} Lebanese pounds", f"{num//1000} thousand lira"])
        if num%1000000 == 0:
            options.append(("مليون ليرة" if ar else "a million lira") if num==1000000
                           else (f"{num//1000000} مليون ليرة" if ar else f"{num//1000000} million LBP"))
    else:
        options = [f"{num} دولار",f"{num}$"] if ar else [f"\u0024{num}",f"{num} USD",f"{num} bucks",f"{num} dollars"]
        if num in NUMBERS:
            options.extend([NUMBERS[num][ar]+(" دولار" if ar else " dollars")]*2)
    s = r.choice(options)
    return s.translate(AR_NUM) if ar and r.random()<.23 else s


def take(pair, side, r):
    return r.choice(pair[side].split("|"))


def render(lang, part, kind, pool, lex, r):
    mixed = lang=="mixed"
    a = int(lang=="arabic" or (mixed and r.random()<.67))
    b = 1-a if mixed else a
    def choose(en, ar, side=a):
        return take((en,ar),side,r)
    time = r.choice(TIMES[a][part])
    place = ("in " if not a else "") + take(PLACES,a,r)
    prefix = r.choice([time, time, time+" "+place, place+" "+time, time+" "+choose(
        "on my way back|while I was out|before I got home|when I went out with friends|while running errands|while I was in town",
        "بطريقي عالبيت|وأنا برا|قبل ما ارجع عالبيت|بس طلعت مع رفقاتي|وأنا عم خلص شوية أشغال|وإحنا بالسوق")])
    sep = r.choice([" ", " ", "، " if a else ", "])
    if kind=="long_context":
        prefix = time+" "+place+" "+take(BACKDROP,a,r)+sep+take(RECALL,a,r)
    if kind=="code_switch":
        prefix = r.choice([time+" "+take(BACKDROP,a,r),prefix+" "+take(RECALL,a,r),
                           time+" "+place+" "+choose("on my lunch break|right after my meeting|before going home|outside the mall",
                                                       "عفرصة الغدا|بس خلص الاجتماع|قبل ما فل|حد المول",b)])
    if kind in ("correction","simulated_asr"):
        prefix += sep+choose("uh|okay so|oh wait|let me remember|um I think|yeah|I nearly forgot|hang on|let me check",
                             "آه|طيب|إيه لحظة|خليني اتذكر|يمكن|إيه|كنت رح انسى|لحظة شوي|خليني شوف")
    text = prefix+sep
    ignored, expenses = [], []
    first = r.choice(pool)
    keys = [first]
    if kind=="simulated_asr":
        keys = [r.choice([k for k in pool if k in CONFUSIONS])]
    if kind in ("shared_verb","same_category","code_switch"):
        others = [k for k in pool if k!=first and (kind!="same_category" or lex[k]["category"]==lex[first]["category"])]
        keys += r.sample(others, min(len(others),r.choice([1,1,2,2,3,4,5]) if kind=="shared_verb" else r.choice([1,1,2])))
    if kind in ("no_expense","negation"):
        skip = r.choice([k for k in pool if k!=first])
        obj = r.choice(lex[skip]["forms"][b])
        cue = choose("I didn't pay for @|I decided against paying for @|I wanted to pay for @ but changed my mind|I skipped @|my friend paid for @|I only checked the price of @|I was going to pay for @ but didn't|I never paid for @|I almost paid for @|I thought about paying for @ but didn't",
                     "ما دفعت حق @|ما دفعت على @|كنت بدي ادفع حق @ بس بطلت|ما صرفت على @|رفيقي دفع حق @|بس سألت عن سعر @|كنت رح ادفع حق @ بس تراجعت|ما حاسبت على @|كنت ع وشك ادفع حق @|فكرت ادفع حق @ بس ما دفعت")
        reason = "other_payer" if cue.startswith(("my friend","رفيقي")) else "not_purchased"
        start = len(text)+cue.index("@")
        ignored.append(dict(item=obj,concept_id=lex[skip]["id"],start=start,end=start+len(obj),reason=reason))
        text += cue.replace("@",obj)
        if kind=="no_expense":
            return text+sep+choose("I spent nothing|no money left my account|I didn't spend anything|keep it off my list|no charge to me|nothing to log",
                                   "ما صرفت شي|ما طلع شي من حسابي|ما دفعت ولا ليرة|ما تسجلا عليي|ما كلفني شي|ما في شي سجله"),[],ignored
        text += choose(" but | instead |, but | and in the end |, in the end "," بس | وبالآخر | بالمقابل |، بس | وبس ")
    post = r.random()<.48
    if kind in ("shared_verb","same_category"):
        text += (choose("I got |I paid for |I covered |I bought ","حسبلي |سجل عندك |دفعت حق |هيدي مصاريفي ") if post
                 else choose("I paid |I spent |I paid out |I put down ","دفعت |صرفت |حسبلي |سجل عندك "))
    bare = kind=="shared_verb" and not post and r.random()<.18
    for i,key in enumerate(keys):
        c = lex[key]
        side = b if not i or not mixed else r.randrange(2)
        item = original = r.choice(c["forms"][side])
        if kind=="simulated_asr":
            original,item = CONFUSIONS[key][side]
        code = r.choice(["USD","USD","LBP"])
        scale = 1000 if code=="LBP" else 1
        prices = BANDS[c["band"]][code=="LBP"]
        num = r.choice(prices)*scale
        unit_side = a if not mixed else r.randrange(2)
        paid = money(num,code,unit_side,r)
        if bare:
            code = None
            num = r.choice(BANDS[c["band"]][0])
            paid = NUMBERS[num][unit_side] if num in NUMBERS and r.random()<.7 else str(num)
        if i:
            text += choose(" and | plus |, | and then |, and | as well as "," و| و | وكمان | وبعدين |، | وفوقها ")
        # Markers bind item, effective amount, and optionally a rejected amount.
        if kind in ("same_category","shared_verb"):
            pattern = choose("@ for #|@ on #","@ على #|@ حق #|@ كرمال #") if not post else choose("# for @|# at @","# بـ @|# ب @")
            if a and not post and side and item.startswith("ال") and r.random()<.65:
                pattern = "@ ع#"
        elif kind=="correction":
            old = r.choice([p for p in prices if p*scale!=num])*scale
            pattern = choose("I paid ~ for # sorry I mean @|I spent ~ on # actually it was @|# cost ~ wait no @|I paid ~ no sorry @ for #|I paid ~ for # scratch that @",
                             "دفعت ~ على # قصدي @|صرفت ~ على # لا لحظة @|حق # طلع ~ لا قصدي @|دفعت ~ عفوا @ على #|دفعت ~ حق # لا مش هيك قصدي @")
        elif kind=="personal_share":
            old = num*r.choice([2,3,4])
            pattern = choose("we paid ~ for # but my share was @|the total for # was ~ and I only paid @|# cost ~ altogether and my part was @|we spent ~ on # and I chipped in @",
                             "دفعنا ~ على # بس حصتي كانت @|حساب # كان ~ وأنا دفعت بس @|حق # طلع ~ بالمجموع وطلع عليي @|صرفنا ~ على # وأنا ساهمت بـ @")
        else:
            pattern = choose("I paid @ for #|I spent @ on #|I paid for # with @|# cost me @|I paid @ towards #|I was charged @ for #|I paid @ for # in cash|I paid @ for # by card|I spent @ on # in cash|I paid @ for # out of my own pocket",
                             "دفعت @ على #|صرفت @ على #|دفعت حق # @|دفعت على # @|دفعت @ كرمال #|حاسبت على # بـ @|دفعت @ حق # كاش|دفعت @ على # بالبطاقة",
                             (1-side if kind=="code_switch" else a))
        values = {"#":item,"@":paid}
        if "~" in pattern:
            values["~"] = money(old,code,unit_side,r)
        spans = {}
        start = len(text)
        for token in re.split("([#@~])",pattern):
            if token in values:
                spans[token] = [len(text),len(text)+len(values[token])]
                text += values[token]
            else:
                text += token
        if "~" in pattern:
            ignored.append(dict(amount=old,currency=code,text=values["~"],start=spans["~"][0],end=spans["~"][1],
                                reason="group_total" if kind=="personal_share" else "corrected_amount"))
        expenses.append(dict(item=item,canonical_item=original,category=c["category"],concept_id=c["id"],
                             amount=num,currency=code,amount_text=paid,amount_span=spans["@"],
                             item_span=spans["#"],start=start,end=len(text)))
    return text,expenses,ignored

def file_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def existing(lang):
    # The previous audit established that lb2 IDs are hashes of clean_text.
    path = V2/(lang+".csv")
    meta = json.loads((V2/"manifest.json").read_text())
    if file_hash(path)!=meta["files"][lang]["sha256"]:
        raise ValueError("v2 hash mismatch")
    keys = set((V2/"prior.txt").read_bytes().splitlines())
    if len(keys)!=326168:
        raise ValueError("Missing legacy/v1 index")
    with path.open("rb") as f:
        next(f)
        keys.update(line[4:36] for line in f)
    if len(keys)!=1326168:
        raise ValueError("v2 overlap index incomplete")
    return keys


def run(lang,root,divisor):
    lex = lexicon()
    seen = existing(lang)
    r = random.Random(SEED+LANGUAGES.index(lang))
    path = root/(lang+".jsonl")
    counts = Counter()
    examples = []
    retries = 0
    with path.open("x",encoding="utf8",newline="\n") as f:
        for part,split in enumerate(SPLITS):
            pool = [k for k,v in lex.items() if v["split"]==split]
            jobs = []
            for kind,quota in QUOTAS.items():
                total = quota[lang=="mixed"]//divisor
                rows = total//10 if part else total-2*(total//10)
                jobs.extend([kind]*rows)
            r.shuffle(jobs)
            for kind in jobs:
                for _ in range(300):
                    text,events,ignored = render(lang,part,kind,pool,lex,r)
                    key = digest(clean_text(text),32)
                    if key.encode() in seen or (kind=="long_context" and len(text.split())<30):
                        retries += 1
                        continue
                    seen.add(key.encode())
                    break
                else:
                    raise ValueError((lang,split,kind,"uniqueness capacity"))
                row = dict(record_id="cv3-"+key,origin="synthetic",language=lang,split=split,scenario=kind,
                           description=text,expense_count=len(events),expenses=events,ignored_mentions=ignored)
                if kind=="simulated_asr":
                    i,j = events[0]["item_span"]
                    row["clean_transcript"] = text[:i]+events[0]["canonical_item"]+text[j:]
                s = json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n"
                f.write(s)
                counts[split+"/"+kind]+=1
                if part==0 and counts[split+"/"+kind]<=2:
                    examples.append(s)
    return dict(rows=sum(counts.values()),sha256=file_hash(path),retries=retries,counts=counts),examples


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,default=OUT)
    p.add_argument("--smoke",action="store_true")
    args=p.parse_args()
    if args.smoke and args.output==OUT:
        p.error("use a separate --output directory")
    root=args.output
    root.mkdir(parents=True,exist_ok=False)
    manifest=dict(seed=SEED,origin="synthetic",files={},concepts=len(lexicon()),
                  source_hashes={str(x.as_posix()):file_hash(x) for x in (
                      ITEMS,Path("data/scenario_catalog.tsv"),Path("data/v2_terms.txt"),
                      V2/"prior.txt",V2/"manifest.json",Path("experiments/build_conversations.py"))})
    with (root/"preview.jsonl").open("x",encoding="utf8",newline="\n") as preview:
        for lang in LANGUAGES:
            stats,samples=run(lang,root,100 if args.smoke else 1)
            manifest["files"][lang]=stats
            preview.writelines(samples)
            print(lang,stats["rows"],flush=True)
    (root/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf8")
