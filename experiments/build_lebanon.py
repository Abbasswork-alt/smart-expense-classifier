"""Run from repository root with python -m experiments.build_lebanon."""
import argparse, csv, hashlib, json, random, re
from pathlib import Path
from collections import Counter
import subprocess, sys
from experiments.v2_previous import previous
from src.scenario_generation import CATEGORIES, LANGUAGES, SPLITS, SOURCE, digest, load_catalog, perturb
from src.text_processing import clean_text

SEED = 20261218
OUT = Path('data/scaled/lebanon_v2')
EN = [
"today|yesterday|last week|last night|this morning|on Monday|on Tuesday|before work|after work|over the weekend|on my day off|on the way back|during my break|earlier today|this afternoon|on Friday|the other day|after lunch|before dinner|this week",
"two days ago|on Saturday|this evening|during the holidays|on my way home|before my shift|over lunch|late last night|on Thursday|a few days ago",
"last weekend|on Wednesday|on Sunday|yesterday afternoon|after my shift|early this morning|at the end of the month|a week ago|before heading home|yesterday evening"]
AR = [
"اليوم|مبارح|هالأسبوع|مبارح بالليل|الصبح|نهار التنين|التلاتا|قبل الشغل|بعد الدوام|بالويكند|بيوم عطلتي|وأنا راجع|بوقت الاستراحة|من شوي|بعد الضهر|الجمعة|من كم يوم|بعد الغدا|قبل العشا|هالجمعة",
"من يومين|السبت|هالمسا|بالأعياد|بطريقي عالبيت|قبل دوامي|وقت الغدا|مبارح بآخر الليل|الخميس|من شي تلات أيام",
"الويكند الماضي|الأربعا|نهار الأحد|مبارح بعد الضهر|بعد شغلي|عالصبح بكير|بآخر الشهر|من أسبوع|قبل ما روح عالبيت|مبارح المسا"]
TIMES = [[s.split('|') for s in a] for a in (EN,AR)]
FRAMES = [
"{}|paid for {}|I paid for {}|add {}|log {}|spent money on {}|I covered {}|paid my share for {}|put down {}|record {}|I spent some money on {}|this payment was for {}|I had to pay for {}|I covered the cost of {}|the charge was for {}|I got charged for {}|that was for {}|I chipped in for {}|my part of the cost of {}|I split the cost of {}",
"{}|دفعت حق {}|دفعت على {}|سجل {}|حط عندك {}|صرفت على {}|دفعت حصتي من كلفة {}|سجلي {}|زيد {}|دفعت بدل {}|هيدي الدفعة كرمال {}|راحوا المصاري على {}|حسبلي {}|أنا اللي دفعت حق {}|اكتب عندك {}|نزللي {}|دفعت مصاري مقابل {}|طلع علي حق {}|هيدا المبلغ مقابل {}|دفعت تكلفة {}"]
FRAMES = [a.split('|') for a in FRAMES]
PAY = [a.split('|') for a in (
"in cash|by card|with my debit card|out of my own pocket|in dollars|in Lebanese pounds|with the cash I had|using my credit card|from my weekly budget|with my own money|in two payments|with some help from my family",
"كاش|بالبطاقة|من حسابي|من جيبتي|بالدولار|باللبناني|نقدي|بالكارت|من مصروف الأسبوع|من مصرياتي|على دفعتين|بمساعدة أهلي")]
VOICE = [a.split('|') for a in (
"um|oh right|wait I forgot|let me think|okay so|uh yeah|oh and|yeah|actually|I mean|hang on|right so",
"إيه|آه صح|لحظة نسيت|خليني اتذكر|طيب يعني|إيه إيه|إيه وكمان|يعني|بصراحة|قصدي|استنى شوي|آه تذكرت")]
JOIN = [a.split('|') for a in (" and | then | plus | and also |; |, and then | as well as "," و | وبعدين | وكمان | وبعدها |؛ |، وغير هيك | وفوقها ")]
ARABIZI = "lyom|mberih|ba3d el sheghel|3al soboh|hal osbou3|abl el dawem|men shway|bel lel".split('|')
AMOUNTS = [a.split('|') for a in ("$5|$20|$10|500000 LBP|five dollars|twenty dollars|a million Lebanese pounds|ten bucks",
"٥ دولار|٢٠ دولار|١٠ دولار|٥٠٠ ألف ليرة|خمس دولارات|عشرين دولار|مليون ليرة|عشرة دولار")]

def catalog():
    d = {c['subcategory']:c for c in load_catalog(Path('data/scenario_catalog.tsv'))}
    lines = Path('data/v2_terms.txt').read_text(encoding='utf-8-sig').splitlines()
    for j in range(0,len(lines),2):
        cat, key, en = lines[j].split(' ',2)
        if key not in d:
            key, split = key.rsplit('_',1)
            assert key not in d and split in SPLITS
            d[key] = dict(category=cat,split=split,concept_id=cat.lower()+':'+key,en_items=[],ar_items=[])
        assert d[key]['category']==cat
        d[key]['en_items'].extend(en.split('|'))
        d[key]['ar_items'].extend(lines[j+1].split('|'))
    return list(d.values())

def phrase(c,lang,part,style,r):
    side = r.randrange(2) if lang=='mixed' else int(lang=='arabic')
    other = 1-side if lang=='mixed' else side
    item = r.choice(c[('en_items','ar_items')[side]])
    frame = r.choice(FRAMES[other][1:] if lang=='mixed' else FRAMES[other])
    when = r.choice(TIMES[side][part])
    pay = r.choice(PAY[other])
    core = frame.format(item)
    if style=='note':
        if lang=='mixed' and r.random()<.4:
            return item+' '+r.choice(TIMES[other][part])
        return r.choice([core,core+' '+when,item+' '+pay,core+' '+pay,when+' '+core])
    if style=='spoken':
        return r.choice(VOICE[other])+' '+r.choice([when+' '+core,core+' '+when,core+' '+pay,when+' '+core+' '+pay])
    if style=='arabizi':
        return r.choice(ARABIZI)+' '+r.choice(FRAMES[1][1:]).format(r.choice(c['en_items']))+' '+pay
    if style=='amount':
        amount = r.choice(AMOUNTS[other])
        return when+' '+('ساهمت بـ '+amount+' كرمال ' if other else 'I put '+amount+' toward ')+item
    if style=='detail':
        place = c.get(('en_place','ar_place')[side],'') if item in c[('en_items','ar_items')[side]][:3] else ''
        return (when+' '+core+' '+(place or pay)).strip()
    return r.choice([when+' '+core+' '+pay,core+' '+pay+' '+when,core+' '+when+' '+pay])

def generate(lang,root,size):
    seen = set((root/'prior.txt').read_text().splitlines())
    r = random.Random(SEED+LANGUAGES.index(lang))
    concepts = catalog()
    counts = Counter()
    retries = 0
    path = root/(lang+'.csv')
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w = csv.writer(f)
        w.writerow('record_id description target_category categories source split family language event_count origin style noise events'.split())
        for part,(split,pct) in enumerate(zip(SPLITS,[80,10,10])):
            pools = {k:[c for c in concepts if c['category']==k and c['split']==split] for k in CATEGORIES}
            for i in range(size*pct//100):
                t = i%100
                n = 1 if t<80 else 2 if t<92 else 3 if t<98 else 4
                labels = [CATEGORIES[(i//100*80+t)%7]] if n==1 else r.sample(CATEGORIES,n)
                for attempt in range(500):
                    selected = [r.choice(pools[k]) for k in labels]
                    x = r.random()
                    style = ('note' if x<.24 else 'spoken' if x<.46 else 'amount' if x<.54 else
                             'detail' if x<.66 else 'arabizi' if lang=='mixed' and x<.74 else 'diary')
                    text = ''
                    events = []
                    noisy = r.random()<.12
                    changed = False
                    for c in selected:
                        if text:
                            text += r.choice(JOIN[r.randrange(2) if lang=='mixed' else int(lang=='arabic')])
                        s = phrase(c,lang,part,style,r)
                        if noisy:
                            orig = s
                            s = perturb(s,lang,r)
                            changed |= orig!=s
                        events.append([c['concept_id'],len(text),len(text)+len(s)])
                        text += s
                    key = digest(clean_text(text),32)
                    if key not in seen:
                        seen.add(key)
                        break
                else:
                    raise RuntimeError((lang,split,i))
                retries += attempt
                family = digest('|'.join(sorted(e[0] for e in events)),24)
                w.writerow(['lb2-'+key,text,labels[0] if n==1 else '',json.dumps(sorted(labels)),SOURCE[lang],
                            split,'lb2-'+family,lang,n,'synthetic',style,'spelling' if changed else '',
                            json.dumps(events,separators=(',',':'))])
                counts[split+':'+str(n)] += 1
    return dict(counts=counts,retries=retries,sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest())

if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--size',type=int,default=1000000)
    p.add_argument('--output',type=Path,default=OUT)
    p.add_argument('--worker',choices=LANGUAGES)
    p.add_argument('--resume',action='store_true')
    args = p.parse_args()
    if args.size<=0 or args.size%1000:
        p.error('size must be a positive multiple of 1000')
    root = args.output
    concepts = catalog()
    if args.worker:
        stats = generate(args.worker,root,args.size)
        (root/(args.worker+'.json')).write_text(json.dumps(stats,indent=2))
        sys.exit()
    if not args.resume:
        root.mkdir(parents=True,exist_ok=False)
        (root/'prior.txt').write_text('\n'.join(sorted(previous())))
    jobs = [subprocess.Popen([sys.executable,'-m','experiments.build_lebanon','--worker',l,
                              '--size',str(args.size),'--output',str(root)]) for l in LANGUAGES]
    if any([job.wait() for job in jobs]):
        raise RuntimeError('generation failed')
    stats = {l:json.loads((root/(l+'.json')).read_text()) for l in LANGUAGES}
    manifest = dict(seed=SEED,per_language=args.size,origin='synthetic',concepts=len(concepts),files=stats)
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print(manifest)
