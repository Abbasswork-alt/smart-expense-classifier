"""Deterministic, local expense extraction before the Unified text classifier.

Match on a length-preserving view. Store spans in Unicode code points into the
original input. No dataset, account information or model is required here.
"""
from dataclasses import dataclass, replace
from decimal import Decimal
import re

FOLD = str.maketrans("أإآى٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٬’،", "اااي01234567890123456789.,',")


def folded(s):
    return s.translate(FOLD)


def alternatives(values):
    return "|".join(re.escape(v) for v in sorted(values, key=len, reverse=True))


WORDS = {}
for number, forms in enumerate((
    "zero صفر", "one واحد وحدة", "two اثنين اتنين تنين", "three ثلاث ثلاثة تلات تلاتة",
    "four اربع اربعة", "five خمس خمسة", "six ست ستة", "seven سبع سبعة",
    "eight ثمان ثمانية تمن تماني تمانية", "nine تسع تسعة", "ten عشر عشرة",
    "eleven حدعش حداش", "twelve تنعش اتنعش تناش", "thirteen تلتعش تلتاش",
    "fourteen اربعتعش", "fifteen خمسطعش خمستعش خمستاش", "sixteen ستعش",
    "seventeen سبعتعش سبعطعش", "eighteen تمنتعش تمنطعش تمنتاش", "nineteen تسعتعش تسعطعش",
)):
    WORDS.update(dict.fromkeys(forms.split(), number))
for number, forms in enumerate(("twenty عشرين", "thirty ثلاثين تلاتين", "forty اربعين",
                                "fifty خمسين", "sixty ستين", "seventy سبعين",
                                "eighty تمانين ثمانين", "ninety تسعين"), 2):
    WORDS.update(dict.fromkeys(forms.split(), number*10))
    for unit in range(1, 10):
        names = [k for k,v in WORDS.items() if v==unit]
        WORDS[forms.split()[0]+" "+names[0]] = number*10+unit
        for n in names[1:]:
            for tens in forms.split()[1:]:
                WORDS[n+" و"+tens] = number*10+unit
WORDS.update({"مية":100,"مئة":100,"ميتين":200,"ميتان":200,"تلتمية":300,"تلاتمية":300,
              "خمسمية":500,"a hundred":100,"one hundred":100,"مية وخمسين":150,
              "مليون ونص":1500000,"مليون":1000000,"a million":1000000,"الفين":2000})
WORDS.update({"اربعمية":400,"ستمية":600,"سبعمية":700,"تمنمية":800,"تسعمية":900})
WORDS.update({base+" و"+word:hundreds+n for base,hundreds in WORDS.items()
              if 100 <= hundreds <= 900 and hundreds%100==0 and not base.isascii()
              for word,n in WORDS.items() if 10 <= n < 100 and not word.isascii() and " " not in word})
WORDS.update({"دولارين":2, "دولار":1, "ليرتين":2})
USD = r"usd\b|dollars?\b|bucks?\b|دولار(?:ات|ين)?\b|\$"
LBP = r"lbp\b|lira[s]?\b|lebanese pounds?\b|لير(?:ة|ه|ات)\b|ل\s*\.?\s*ل\b\.?"
PRICE = re.compile(
    r"(?:(?<!\w)|(?<=\b[وب])|(?<=\bوب)|(?<=بـ))"
    rf"(?:(?P<before>\$|usd\b|lbp\b)\s*)?"
    r"(?:(?P<millions>مليونين|مليون)\s+و\s*(?=[^,;]{1,24}\s+الف\b))?"
    rf"(?P<number>\d{{1,3}}(?:,\d{{3}})+(?:\.\d+)?|\d+(?:\.\d+)?|{alternatives(WORDS)})"
    r"(?:\s*(?P<scale>thousand|million|الف|الاف|مليون|ملايين|k)\b)?"
    rf"(?:\s*(?P<unit>{USD}|{LBP}))?(?!\w)", re.I)
BARE_BEFORE = re.compile(
    r"(?:\b(?:paid|spent|for|at|cost|was|mean|actually|و?دفعت|صرفت|حق|بـ?|قصدي|عفوا|سجل|و)|[+,،$])\s*$",re.I)
BARE_AFTER = re.compile(r"^\s*(?:on\b|for\b|toward|ع(?:ال|لى|لي)|حق\b|كرمال\b|دولار|ليرة)",re.I)
QUANTITY = re.compile(r"^\s*(?:days?|hours?|months?|weeks?|nights?|tickets?|pairs?|kg|km|minutes?|اشهر|ايام|ساعات|سنين|اشخاص)\b",re.I)


@dataclass(frozen=True)
class Price:
    start: int
    end: int
    value: int | float
    currency: str | None


def prices(s):
    for m in PRICE.finditer(s):
        num = m["number"].lower()
        value = Decimal(WORDS[num]) if num in WORDS else Decimal(num.replace(",",""))
        if m["scale"]:
            value *= 1000000 if m["scale"].lower() in ("million","مليون","ملايين") else 1000
        if m["millions"]:
            value += 2000000 if m["millions"]=="مليونين" else 1000000
        unit = m["unit"] or m["before"]
        if num in ("دولار","دولارين","ليرتين"):
            unit = "ليرة" if num=="ليرتين" else "دولار"
        currency = ("USD" if re.fullmatch(USD,unit,re.I) else "LBP") if unit else None
        if not unit and not m["scale"]:
            left, right = s[:m.start()], s[m.end():]
            # A leading count in "3 movie tickets for $24" is not a price.
            if not left.strip() and re.match(r"\s+[^\W\d_]",right) and not BARE_AFTER.match(right):
                if re.search(r"[$]|\d+\s*(?:usd|lbp|dollars?|دولار|ليرة)|\bfor\b", right, re.I):
                    continue
            if (QUANTITY.match(right) or right.startswith(("/",":")) or left.endswith(("/",":")) or
                    not (BARE_AFTER.match(right) or BARE_BEFORE.search(left) or
                         (num[0].isdigit() and (not right.strip() or not left.strip())))):
                continue
        if value>10**12:
            continue
        yield Price(m.start(),m.end(),int(value) if value==int(value) else float(value),currency)


# Strong clause boundaries and weak list separators. An attached Lebanese waw can
# be a conjunction, but is also the first letter of many ordinary words.
VERB = (r"(?:bought|paid|pay(?:ed|ing)?(?=\s+for\b)|took|purchased|ordered|(?<!what I )spent|booked|got(?!\s+(?:home|back|there|to)\b)|"
        r"(?:went\s+shopping|shopped)\s+for|picked up|grabbed|"
        r"had(?=\s+(?:(?:a|an|some|my)\s+)?(?:cup of |glass of )?(?:coffee|tea|breakfast|lunch|dinner)\b)|"
        r"شربت|covered|chipped in|split the cost|was charged|had to pay|اشتريت|شريت|دفعت|طلبت(?!\s+مني)|"
        r"اخدت|اخذت|ركبت|حجزت|(?<!شو )صرفت|حاسبت|جبت|عب[يّ]+ت|سددت|دفعنا|صرفنا)")
PAY = re.compile(rf"(?<!\w)(?:و)?(?:I\s+|we\s+|انا\s+)?{VERB}\b",re.I)
START = re.compile(rf"^(?:(?:I|we|انا)\s+)?(?:{VERB}|add|log|record|put down|that was for|"
                   r"this payment|the charge|my part|سجل|سجلي|حط عندك|زيد|حسبلي|نزللي|اكتب|"
                   r"هيدي الدفعة|هيدا المبلغ|طلع علي|راحوا المصاري|حق|ما دفعت|didn't (?:buy|pay|spend)|did not (?:pay|buy|spend))\b",re.I)
HARD = re.compile(r"(?:[;؛\n]+[ \t]*(?:(?:then|also|وبعدين|وكمان)\s+)?|"
                  r"\.\s+(?=(?:\w+\s+){1,3}(?:كان(?:ت)?|was|were)\s+(?:free|ببلاش)\b)|"
                  r"\.\s+(?:I also recorded this:|separately,?|also,?|وبشكل منفصل،?|وعندي كمان هالدفعة:?)\s+|"
                  r"\s+(?:i also recorded this|separately(?!\s+for\b)|وبشكل منفصل|وعندي كمان هالدفعة)\s+|"
                  r"(?<!\bايه)[،,]?\s+(?:and then|and also|then|(?<!playstation )plus|as well as|وبعدين|وكمان|وبعدها|وفوقها|وغير هيك|ثم)\s+|"
                  r"\s+[+&]\s+)",re.I)
SOFT = re.compile(r"(?:[,،](?!\d{3}\b)\s*(?:and\s+|ثم\s+|و\s*)?|"
                  rf"\.(?!\d)\s+(?:and\s+|و(?={VERB}\b))?|\s+(?:and\s+|/\s+|و\s*))",re.I)
# A separate item with its own free-price predicate, e.g. "the tea was
# on the house". A pronoun such as "it" can refer back to the priced item.
FREE_ITEM = re.compile(
    r"^(?!(?:it|that|this|they|both|everything|all|هو|هي|هيدا|هيدي|الكل)\b)"
    r"(?:[^\W\d_]+\s+){1,5}(?:was|is|كان|كانت)\s+"
    r"(?:free|complimentary|on the house|ببلاش|مجانا|مجاني(?:ة)?)\b", re.I)
REVISE = re.compile(r"\b(?:sorry|i mean|actually it was|actually(?=\s*(?:[$\d]|$))|wait no|no sorry|scratch that|make that|"
                    r"correction|قصدي|عفوا|لا لحظة|يعني قصدي|لا مش هيك|صحح)\b",re.I)
SHARE = re.compile(r"\b(?:my (?:own )?(?:part|share|portion)|i (?:only paid|chipped in)|"
                   r"و?(?:حصتي|نصيبي|طلع عليي?|انا (?:دفعت|ساهمت)))\b",re.I)
NEG = re.compile(r"\b(?:(?:didn't|did not|never|won't|haven't|don't|almost|nearly|wanted to|"
                 r"was going to|planning to|going to|need to|might|will|decided against)\s+"
                 r"(?:pay(?:ing)?|paid|buy|bought|spend|spent|order|book|take|get|purchase)|skipped|cancelled|canceled|"
                 r"only checked the price|thought about paying|spent (?:nothing|no money)|no (?:charge|expenses?)|"
                 r"nothing to log|(?:my (?:friend|brother|sister|dad|mom)|someone else|he|she) paid|"
                 r"و?(?:ما\s*(?:دفعت|اشتريت|شريت|صرفت|طلبت|حاسبت|كلفني|طلع شي)|"
                 r"(?:ما |مش )?(?:رح|بدي|ناوي|لازم) (?:ادفع|اشتري|اخد|اطلب|احجز|اصرف)|"
                 r"كنت (?:بدي|رح|ع وشك) (?:ادفع|اشتري|اخد|اطلب|احجز)|فكرت (?:ادفع|اشتري)|سالت عن سعر|لغيت|بطلت|ما في شي سجله|"
                 r"(?:رفيقي|رفيقتي|خيي|اختي|بيي|امي|هو|هي) دفع(?:ت)?))\b",re.I)
PIVOT = re.compile(r"\b(?:but|instead|in the end|except(?: for)?|only|بس|وبس|وبالاخر|بالاخر|المقابل|بالمقابل|الا|غير|ولكن|لكن)\b",re.I)
STRIP = " ,،.؛;:\r\n\t"
TRAILING_RESULT = re.compile(
    r"[ \t]+(?:Bills|Entertainment|Food|Health|Other|Shopping|Transport)"
    r"[ \t]*\r?\n[ \t]*Scores(?: and review status)?[ \t\r\n]*\Z")
ACTION = re.compile(r"\b(?:record(?! of)|add|(?<!to )log|put down|this payment|that was for|"
                    r"سجل(?! شو| هلق)|سجلي|حط عندك|اكتب عندك|حسبلي|نزللي|هيدي الدفعة|هيدا المبلغ|زيد)\b",re.I)
FILLER = re.compile(r"(?:oh|uh|um|yeah|طيب|ايه|اه|يعني|لحظة|اوكي)",re.I)
# Conservative hints for an unpriced list or a transcript with no punctuation.
# These only establish boundaries. Categories always come from the classifier.
HINTS = (
    "coffee|lunch|dinner|pizza|breakfast|sandwich|groceries|food|shawarma|manakish|"
    "قهوة|قهوه|بيتزا|منقوشة|مناقيش|غدا|عشا|شاورما|اكل|فطور|سندويش|ترويقة",
    "gas|petrol|gasoline|fuel|taxi|uber|parking|bus fare|bus|"
    "بنزين|تاكسي|تكسي|سرفيس|سيرفيس|باركينغ|باركينج|باص|اوبر",
    "electricity|wifi|wi-fi|internet|generator|phone bill|"
    "كهربا|كهرباء|نت|انترنت|اشتراك الموتور|اشتراك المولد|تشريج|فواتير",
    "medicine|meds|pills|doctor|دوا|دواء|ادوية|كشفية|معاينة|دكتور",
    "shoes|charger|clothes|قميص|تياب|شاحن|سماعات|كنزة",
    "netflix|cinema|movie tickets|سينما|نتفلكس",
    "rent|hotel|haircut|اجار البيت|ايجار البيت|فندق|حلاق",
)
ITEM = re.compile(r"(?<!\w)(?:(?:ع?ال|لل|ب)?(?:ـ\s*)?)?(?:" +
                  "|".join("("+group+")" for group in HINTS) + r")(?!\w)", re.I)


def distinct_items(left,right):
    # Don't split "coffee and cake", "bread and milk", or a single bundle price.
    first=list(ITEM.finditer(left))
    second=ITEM.search(right,0,30)
    return (first and second and first[-1].lastindex!=second.lastindex and
            not left[first[-1].end():].strip() and
            re.fullmatch(r"(?:(?:a|the|حق|على|علي|اشتراك|فاتورة)\s+)?",right[:second.start()],re.I))


TOTAL = re.compile(r"^(?:and\s+)?(?:the\s+)?(?:grand total|total(?: cost)?|altogether|in total|"
                   r"و?المجموع|و?التوتال|و?الاجمالي|بالمجموع)(?:\s+(?:is|was|of|صار|طلع))?\s*[:=]?\s*",re.I)
EACH = re.compile(r"\b(?:each|apiece|per (?:item|person|ticket)|كل (?:فيلم|تذكرة)|للوحدة|للواحد|الواحدة|الواحد)\b",re.I)
ARABIC_CINEMA_COUNT = re.compile(
    r"(?<![\w.\-])(?:(?P<count>[1-9]\d{0,3})\s+(?:افلام|تذاكر)|فيلمين|تذكرتين)\b"
    r"(?:\s+(?:بالسينما|سينما))?\s*,?\s*(?:كل\s+(?:فيلم|تذكرة)\s*)?(?:بـ?\s*)?$")
DRIVER_PAYMENT = re.compile(r"(?:دفعت|دفعنا|حاسبت)\s+(?:للسواق|للسائق)\s*$|(?:i |we )?paid the driver\s*$", re.I)
RIDE = re.compile(r"\b(?:taxi|cab|uber|تاكسي|تكسي|سرفيس)\b", re.I)
COUNTED_UNIT = re.compile(
    r"(?<![\w.\-])(?P<count>[1-9]\d{0,3}|one|two|three|four|five|six|seven|eight|nine|ten)\s+"
    r"(?P<item>movie ticket|ticket|movie|sandwich|coffee|book|meal)(?:es|s)?\b"
    r"\s*[,;:]?\s*(?:(?:at|for)\s+|each\s+(?:(?P=item)(?:es|s)?\s+)?(?:was\s+|cost\s+|is\s+)?)?$", re.I)
PAYMENT_DETAIL = re.compile(
    r"^(?:(?:already |i |we )?paid|دفعت|دفعنا|حاسبت)(?:\s+"
    r"(?:cash|upfront|in cash|by card|online|on pickup|the balance|in full|كاش|اونلاين|سلف|عالباب|"
    r"عالموقع|عربون|نص المبلغ|الفرق|انا|عن الكل|قبل ما|للسائق|حقها|الرسوم|اول قسط)\b.*)?[. ]*$", re.I)


def priced_list_item(text):
    """Recognize a short item and its own trailing price in a receipt-style list."""
    amounts = list(prices(text))
    if len(amounts) != 1 or text[amounts[0].end:].strip(STRIP):
        return False
    name = re.sub(r"\s+(?:for|at|بـ?)\s*$", "", text[:amounts[0].start].strip(), flags=re.I)
    return ITEM.fullmatch(name) is not None


def list_boundaries(s, amounts):
    """Choose a separator between price anchors, protecting compound nouns."""
    occupied = [(p.start,p.end) for p in amounts]
    prev = 0
    separators = list(SOFT.finditer(s))
    for index, m in enumerate(separators):
        if any(a<m.end() and m.start()<b for a,b in occupied):
            continue
        left,right = s[prev:m.start()],s[m.end():]
        if not left.strip() or not right.strip() or FILLER.fullmatch(left.strip()) or right.startswith("طلبت مني"):
            continue
        if SHARE.match(right) or REVISE.match(right):
            continue
        before = [p for p in amounts if prev<=p.start and p.end<=m.start()]
        after = [p for p in amounts if p.start>=m.end()]
        clause_end = separators[index+1].start() if index+1 < len(separators) else len(s)
        if not before and after and RIDE.search(left) and DRIVER_PAYMENT.fullmatch(s[m.end():after[0].start]):
            if not re.match(r"\s+(?:for\b|ع(?:ال|لى)|حق\b)", s[after[0].end:], re.I):
                continue
        if before and after and TOTAL.fullmatch(s[m.end():after[0].start]):
            continue
        if after and re.fullmatch(r"(?:(?:i |we )?paid|دفعت|حاسبت)\s*",s[m.end():after[0].start],re.I):
            if not before and after[0].end <= clause_end and re.fullmatch(
                    r"for (?:it|them)|حقها|حقه|حقهم|تمنها|ثمنها",
                    s[after[0].end:clause_end].strip(STRIP), re.I):
                continue
            tail = s[after[0].end:].strip(STRIP)
            if not before and not non_expense(left) and re.match(r"^بالمجموع(?:$|[.,;]|\s+و)",tail):
                continue
            if (not tail or re.fullmatch(r"(?:in )?cash|by card|كاش|سلف",tail,re.I)) and (
                    ITEM.search(left) or PAY.search(left)) and not NEG.search(left):
                continue
        if not (before and after) and not NEG.search(left):
            if PAYMENT_DETAIL.match(right) or re.fullmatch("booked|ordered", left.strip(), re.I):
                continue
            if re.match(r"^(?:دفعت|حاسبت|دفعنا|اشتريت)\b",right) and re.match(
                    r"^(?:مرقت|نزلنا|بدّ?لت|ضل|خربت|بعتت|وصلتني|عملت|سجّ?لت)\b",left) and not (
                    before or ITEM.search(left) or PAY.search(left) or ACTION.search(left)):
                continue
            if re.fullmatch(r"(?:دفعت|حاسبت|دفعنا)\s+\S+",right) and after:
                continue
        # "Yesterday, I paid ..." is a single clause. Commas after a location,
        # hesitation or backstory should not produce fictitious purchases.
        plain_pause = m[0].strip() == "," or m[0].startswith(".")
        if (plain_pause or right.startswith(("سجل","حسبلي","اكتب","حط عندك"))) and not (
                before or PAY.search(left) or ACTION.search(left) or ITEM.match(left)):
            continue
        if NEG.search(left) and not before and not START.match(right):
            continue
        if ((before or PAY.search(left)) and FREE_ITEM.match(right)
                and not s.rstrip().endswith(("?", "؟"))):
            yield m.span()
            prev = m.end()
            continue
        starts = START.match(right) or (
            (PAY.search(left) or ACTION.search(left)) and
            (PAY.search(right,0,35) or ACTION.search(right,0,35)) and
            not SOFT.search(right,0, min(20,len(right))))
        if m[0].strip() == "/" and not (before and after and
                re.search(r"[^\W\d_]", left[:before[-1].start] + s[before[-1].end:m.start()]) and
                re.search(r"[^\W\d_]", s[m.end():after[0].start] + s[after[0].end:])):
            continue
        if starts and not (right.lower().startswith("i paid") and re.search(r"\b(?:we paid|total|altogether)\b",left,re.I)):
            yield m.span()
            prev=m.end()
            continue
        # In a comma list, a price on a middle entry is local to that item.
        # A single final price can instead describe a bundle.
        if m[0].startswith(",") and amounts:
            middle = s[m.end():clause_end] if index+1 < len(separators) else ""
            tail = s[m.end():clause_end].strip(STRIP)
            if ((ITEM.fullmatch(left.strip()) and priced_list_item(middle)) or
                    (priced_list_item(left) and ITEM.fullmatch(tail))):
                yield m.span()
                prev = m.end()
                continue
        if not amounts and not NEG.search(s) and distinct_items(left,right):
            yield m.span()
            prev=m.end()
            continue
        if not before or not after:
            continue
        between = s[before[-1].end:after[0].start]
        if REVISE.search(between) or SHARE.search(between):
            continue
        # A conjunction inside "rice and beans for $3" should not win over
        # the one immediately following the preceding price.
        if (not s[before[-1].end:m.start()].strip() or
                not s[m.end():after[0].start].strip() or
                not SOFT.search(s[m.end():after[0].start])):
            yield m.span()
            prev=m.end()


def transcript_spans(s,start,end):
    """Recover lists like 'coffee $3 taxi $5' only if each price has an item."""
    chunk=s[start:end]
    amounts=list(prices(chunk)) if len(chunk)>3 else []
    if len(amounts)>1 and not (SHARE.search(chunk) or REVISE.search(chunk) or NEG.search(chunk)
                               or TOTAL.match(chunk[amounts[-2].end:].lstrip(STRIP))):
        first=bool(ITEM.search(chunk,0,amounts[0].start))
        cuts=([p.end for p in amounts[:-1]] if first else [p.start for p in amounts[1:]])
        ranges=list(zip([0]+cuts,cuts+[len(chunk)]))
        if all(len(list(ITEM.finditer(chunk,i,j)))==1 for i,j in ranges):
            for i,j in ranges:
                yield start+i,start+j
            return
    yield start,end


def clause_spans(s):
    left=0
    for boundary in [*HARD.finditer(s),None]:
        right=boundary.start() if boundary else len(s)
        clause=s[left:right]
        offset=0
        candidates=list(prices(clause))
        # Dictation can set off a leading price with commas before its item.
        # Mask just those pauses for boundary detection, retaining source offsets.
        for price in candidates:
            opening = re.search(r"\b(?:bought|purchased|ordered)\s*(,)\s*for\s*$", clause[:price.start], re.I)
            closing = re.match(r"\s*(,)\s*(?=[a-z])", clause[price.end:], re.I)
            if opening and closing:
                a, b = opening.start(1), price.end + closing.start(1)
                clause = clause[:a] + " " + clause[a+1:b] + " " + clause[b+1:]
        for start,end in list_boundaries(clause,candidates):
            if len(candidates)>1:
                yield from transcript_spans(s,left+offset,left+start)
            else:
                yield left+offset,left+start
            offset=end
        if len(candidates)>1:
            yield from transcript_spans(s,left+offset,right)
        else:
            yield left+offset,right
        if boundary:
            left=boundary.end()


# Map short local expressions to equivalent words already understood by the
# standalone classifier. Never replace a token inside a longer product name.
ALIASES = {
    "بنزين":"بنزين للسيارة","البنزين":"بنزين للسيارة","petrol":"gas for the car",
    "قهوة":"coffee","القهوة":"coffee","قهوه":"coffee","القهوه":"coffee",
    "باركينغ":"parking","الباركينغ":"parking","باركينج":"parking","باركنغ":"parking",
    "نت":"اشتراك النت","النت":"اشتراك النت","واي فاي":"internet bill","الواي فاي":"internet bill",
    "سرفيس":"أجرة سرفيس","سيرفيس":"أجرة سرفيس","تكسي":"تاكسي","سير فيس":"أجرة سرفيس",
    "دوا":"medicine","الدوا":"medicine","ادوية":"medicine","دواء":"medicine",
    "عشا":"dinner","العشا":"dinner","غدا":"lunch","الغدا":"lunch",
    "الكهربا":"فاتورة كهرباء","كهربا":"فاتورة كهرباء","الموتور":"اشتراك الموتور",
    "charger":"phone charger","شاحن":"phone charger","سماعات":"headphones",
    "قنينة مي":"bottled water","منقوشة":"منقوشة زعتر","ترويقة":"breakfast",
}
LEAD = re.compile(r"^(?:(?:only|just|another|for|towards?|on|out|the cost of|my share of|"
                  r"على|علي|حق|كرمال|بدل|مقابل|بس|مصاري|بـ?)\s+)+",re.I)
TAIL = re.compile(r"\s+(?:for|on|with|at|was|(?:that\s+)?cost(?: me)?(?:\s+(?:around|about|approximately))?|in cash|by card|out of my own pocket|"
                  r"كاش|بالبطاقة|بـ?|طلع|كان|حق|على|علي)\s*$",re.I)


@dataclass(frozen=True)
class Purchase:
    description: str
    model_text: str
    start: int
    end: int
    price: Price | None
    resolution: str | None
    warning: str | None


INTENTS = {
    "refund": r"refund(?:ed|s)?|reimbursed|cashback|money back|returned .{0,45} for credit|"
              r"رجعولي|ردولي|رجعوا لي|استرديت|استرجعت|استرجاع|رجعتلي المصاري",
    "income": r"(?:salary|paycheck|paycheque|wages) (?:came|arrived|deposited|credited|hit|received)|"
              r"received (?:my |a )?(?:salary|wages|paycheck|payment|cash|money)|"
              r"earned|got paid|i was paid|paid me|sent me (?:money|cash)|(?:قبضت|نزل|وصلني|استلمت) (?:معاشي|الراتب|راتبي|المعاش)",
    "question": r"how (?:much|many)|what (?:is|was|would|does|did) .{0,40}(?:cost|price)|"
                r"should i|can i|قديش|اديش|كم سعر|شو سعر",
    "planned": r"remind me|thinking (?:of|about)|i(?:'ll| will| plan to| intend to| want to| need to| might| may) "
               r"(?:get|buy|pay|order|book|spend)|i owe|haven't paid|not yet paid|"
               r"ذكرني|ناوي|ناوية|(?:عبالي|ع بالي|ببالي|بفكر|نفسي|بدي|رح|حابب|حابة)"
               r"(?:\s+\w+){0,3}\s+(?:اشتري|ادفع|اطلب|احجز|جيب|اخد)",
    "no_spend": r"(?:paid|pay|cost|spent) (?:me )?(?:nothing|zero)|(?:was|is|for|got it|came) free|"
                r"free of charge|on the house|no payment|no purchase|complimentary|treated me to|"
              r"كان(?:ت)? free|ببلاش|مجانا|مجاني|عزمني|عزمتني|ما كلفني|ما صرفت|ما دفعت|"
                r"ع(?:لي)?\s*حساب (?:خيي|اخي|اختي|بيي|امي|رفيقي|رفيقتي|صاحبي|صاحبتي|الشركة|المحل|البيت|حدا تاني)|"
                r"on (?:my (?:brother|sister|friend|dad|mom)'s|the company['’]s) tab",
}
INTENTS = {name:re.compile(r"\b(?:"+pattern+r")\b",re.I) for name,pattern in INTENTS.items()}
GREETING = re.compile(r"(?:hey(?: there)?|hi|hello|good morning|thanks?|thank you|مرحبا|اهلا|صباح الخير|شكرا)[\W_]*",re.I)


def non_expense(s):
    """Describe strong evidence against recording an expense, per clause."""
    s=folded(s).strip(STRIP)
    if not re.search(r"[^\W\d_]",s) or GREETING.fullmatch(s) or re.fullmatch(r"(.)\1{3,}",s):
        return "unknown"
    if s.endswith(("?","؟")):
        return "question"
    for name,pattern in INTENTS.items():
        if pattern.search(s):
            return name
    if NEG.search(s):
        return "no_spend"
    return None


def positive_range(s):
    """Discard explicitly unspent clauses, including another person's payment."""
    neg=NEG.search(s)
    if not neg:
        if non_expense(s):
            for pivot in PIVOT.finditer(s):
                tail=s[pivot.end():]
                if PAY.search(tail) and not non_expense(tail):
                    return pivot.end(),len(s)
            return 0,0
        return 0,len(s)
    left=s[:neg.start()].rstrip(STRIP)
    if PAY.search(left):
        if re.search(r"(?:cancelled|canceled|لغيت|بطلت)",neg[0],re.I):
            return 0,0
        return 0,len(re.sub(r"\s+(?:but|and|بس|و)$","",left,flags=re.I))
    for pivot in PIVOT.finditer(s,neg.end()):
        tail=s[pivot.end():].strip(STRIP)
        if not tail or NEG.search(tail):
            continue
        if PAY.search(tail) or list(prices(tail)):
            return pivot.end(),len(s)
    return 0,0


# Only trim payment details when the clause ends there. A following
# "for <item>" can carry the purchase itself.
PAYMENT_ONLY = re.compile(
    r"(?:took\s+(?:cash|cards?|credit cards?)"
    r"(?:\s+only(?:\s+so\s+(?:i|we)\s+paid\s+(?:in cash|in notes|by card))?|"
    r"\s+so\s+(?:i|we)\s+paid\s+(?:in cash|in notes|by card))|"
    r"(?:took|(?:i\s+|we\s+)?paid)\s+(?:(?:my|our)\s+(?:half|share|portion)|"
    r"(?:the|my|our)\s+(?:first|last|next|final|monthly)\s+(?:payment|install?ments?)))"
    r"(?:\s+(?:early|late|today|yesterday|on time))?[.! ]*", re.I)


def focus(raw,amounts,decision):
    # Do not summarize the user's message. Isolate the purchase phrase, while
    # keeping the original clause and effective price separately available.
    s=folded(raw)
    end=decision.start() if decision else len(s)
    lead=PAY.search(s,0,end) or ACTION.search(s,0,end)
    begin=0
    if lead and (not amounts or lead.start()<amounts[0].start):
        begin=lead.end()
        # In "my provider took its fee" or "boots ... I got them" the
        # purchase is before the verb. A pronoun alone loses the category.
        if lead.start() and PAYMENT_ONLY.fullmatch(s,lead.start(),end):
            prefix = re.sub(r"\s+(?:so|and)\s*$", "", s[:lead.start()], flags=re.I)
            begin,end=0,len(prefix)
        elif lead.start() and (re.fullmatch(
                             r"\s*(?:(?:its|their) (?:fee|payment|monthly payment)\b.*|"
                             r"it|them|today|yesterday|this morning)[. ]*", s[begin:end], re.I) or
                             PAYMENT_DETAIL.fullmatch(s[lead.start():].lstrip("و")) or
                             (amounts and not s[lead.end():amounts[0].start].strip()
                              and s[amounts[0].end:].strip(STRIP) in ("", "بالمجموع"))):
            begin,end=0,lead.start()
    if decision and len(amounts)>=2 and not s[begin:amounts[0].start].strip(STRIP):
        if not s[amounts[0].end:decision.start()].strip(STRIP):
            begin,end=amounts[-1].end,len(s)
    chunk=raw[begin:end]
    for price in reversed(amounts):
        if begin<=price.start and price.end<=end:
            chunk=chunk[:price.start-begin]+" "+chunk[price.end-begin:]
    chunk=" ".join(chunk.split()).strip(STRIP)
    if amounts:
        chunk = re.sub(r"(?:,?\s+and\s+(?:(?:i|we)\s+)?paid\s+for (?:it|them)|"
                       r"[,،]?\s+و\s*(?:دفعت|حاسبت)\s+(?:حقها|حقه|حقهم|تمنها|ثمنها))$",
                       "", chunk, flags=re.I)
    chunk=re.sub(r"\s+(?:بس|but|and|لا|بالمجموع|altogether|ورجعت عالبيت)$","",chunk,flags=re.I)
    chunk=LEAD.sub("",chunk).strip(STRIP)
    chunk=TAIL.sub("",chunk).strip(STRIP)
    # Keep the product when a trailing purpose describes an outing.
    chunk=re.sub(r"\s+(?:for (?:my |our |a |the )?(?:\w+ ){0,2}(?:trip|commute|vacation)|"
                 r"لمشوار|كرمال (?:الطلعة|السفرة))\b.*$", "", chunk, flags=re.I)
    if re.match(r"^(?:عال|لل)ـ?\s+",chunk):
        chunk=chunk.split(maxsplit=1)[-1]
    elif chunk.startswith("عال"):
        chunk=chunk[1:]
    if chunk.startswith("لل") and len(chunk)>3:
        chunk="ا"+chunk[1:]
    return ALIASES.get(folded(chunk).lower(),chunk) or raw


def total_suffix(view):
    """Separate a final receipt total from item prices, preserving original offsets."""
    amounts=list(prices(view))
    if len(amounts)<2 or view[amounts[-1].end:].strip(STRIP):
        return None
    previous,last=amounts[-2:]
    between=view[previous.end:last.start]
    for boundary in re.finditer(r"(?:^|[\s,;؛]+)",between):
        if TOTAL.fullmatch(between[boundary.end():]):
            return previous.end+boundary.start(),last
    return None


def extract(description):
    text=TRAILING_RESULT.sub("",description)
    view=folded(text)
    summary=total_suffix(view)
    if summary:
        view=view[:summary[0]]
    items=[]
    for a,b in clause_spans(view):
        lo,hi=positive_range(view[a:b])
        start,end=a+lo,a+hi
        while start<end and text[start] in STRIP:
            start+=1
        while end>start and text[end-1] in STRIP:
            end-=1
        if start>=end:
            continue
        raw=text[start:end]
        s=view[start:end]
        amounts=list(prices(s))
        if amounts and all(p.value==0 for p in amounts):
            continue
        if len(amounts)==1 and not re.search(r"[^\W\d_]",s[:amounts[0].start]+s[amounts[0].end:]):
            continue
        decision=resolution=warning=price=None
        if len(amounts)>1:
            decision=REVISE.search(s,amounts[0].end,amounts[-1].start)
            if decision:
                resolution="correction"
            else:
                decision=SHARE.search(s,amounts[0].end,amounts[-1].start)
                if decision:
                    resolution="personal_share"
        first_share=(len(amounts)==2 and re.search(r"\bmy\s*$",s[:amounts[0].start],re.I)
                     and re.match(r"\s*(?:share|portion|part)\b",s[amounts[0].end:],re.I))
        if first_share:
            resolution="personal_share"
        restated=(len(amounts)==2 and amounts[0].value==amounts[1].value
                  and amounts[0].currency==amounts[1].currency and re.fullmatch(
                      r"\s*[, ]*\s*(?:and |و)?(?:i |we )?(?:paid|دفعت|حاسبت)\s*",
                      s[amounts[0].end:amounts[1].start],re.I))
        if amounts and (len(amounts)==1 or decision or first_share or restated):
            p=amounts[0] if first_share else amounts[-1]
            price=Price(start+p.start,start+p.end,p.value,p.currency)
            if len(amounts)==1 and EACH.search(s) and not summary:
                counted = COUNTED_UNIT.search(re.sub(r"\bmoveis\b", "movies", s[:p.start], flags=re.I))
                if not counted:
                    counted = ARABIC_CINEMA_COUNT.search(s[:p.start])
                if (counted and p.currency and EACH.search(s, counted.start())
                        and re.fullmatch(r"\s*(?:each|apiece|per ticket|للوحدة|للواحد|الواحدة|الواحد)?\s*", s[p.end:], re.I)):
                    count = (counted["count"] or "2").lower()
                    quantity = int(count) if count.isdigit() else WORDS[count]
                    total = Decimal(str(p.value)) * quantity
                    price = Price(start+counted.start(),start+p.end,int(total) if total==int(total) else float(total),p.currency)
                    resolution = "quantity_times_unit_price"
                else:
                    price=None
                    warning="Unit price only. Confirm the total."
            if price and not price.currency:
                warning="Currency not stated. Confirm the amount and currency."
        elif amounts:
            warning="Several amounts found. Confirm the purchases separately."
        if price and len(amounts)==1 and not summary and re.fullmatch(
                r"(?:(?:i|we)\s+)?(?:paid|payed|spent)\s*", s[:p.start], re.I):
            pair = re.compile(r"\s*for\s+both\s+(.+?)\s+and\s+(.+)", re.I).fullmatch(s, p.end)
            if pair and not re.search(r"\b(?:total|altogether|combined|together|and)\b",
                                      " ".join(pair.groups()), re.I):
                for group in (1, 2):
                    left, right = pair.span(group)
                    item = raw[left:right]
                    normalized = re.sub(r"\bcoffe\b", "coffee", item, flags=re.I)
                    items.append(Purchase(normalized, normalized, start+left, start+right, price,
                                          "price_per_item", warning))
                continue
        model_text=focus(raw,amounts,decision)
        if items and price and items[-1].price and raw.casefold()==items[-1].description.casefold():
            items[-1]=replace(items[-1],warning="Repeated identical entry counted once. Confirm the number of purchases.")
            continue
        items.append(Purchase(raw,model_text,start,end,price,resolution,warning))
    if summary and items:
        total=summary[1]
        if len(items)==1 and EACH.search(view) and not items[0].resolution:
            item=items[0]
            items[0]=replace(item,description=text[item.start:total.end],end=total.end,price=total,
                             resolution="total",warning=None if total.currency else "Confirm currency.")
        elif not all(i.price and i.price.currency==total.currency for i in items) or (
                sum(Decimal(str(i.price.value)) for i in items)!=Decimal(str(total.value))):
            items=[replace(i,warning="Receipt total differs or cannot be verified. Confirm amounts.") for i in items]
    return items

