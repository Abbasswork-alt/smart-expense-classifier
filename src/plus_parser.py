"""Optional multilingual parser. Every returned span refers to the original note."""
from dataclasses import replace
import re

from src import conversation as base

MARK = re.compile(r"[\u0640\u064b-\u065f\u0670]")
# Separate abandoned plans from completed payments, but keep "بس حصتي" and
# "دفعت بس ..." in the current clause. Only trim an explicit negative prefix.
CONTRAST = re.compile(r"\b(?:بس|لكن|ولكن|بالاخير|بالاخر|but|instead)\s+", re.I)
ABANDONED = re.compile(
    r"\b(?:و?ما\s*(?:ركبت|اخدت|جبت|حجزت|شريت|اشتريت|دفعت|طلبت)|"
    r"كنت (?:ناوي[ةه]?|بدي|رح)|فكرت|بدي|ما بدي|لغيت|بطلت|"
    r"i (?:wanted to|was going to|didn't|did not|almost))\b", re.I)
ACTION = re.compile(r"\b(?:و?(?:اشتريت|دفعت|ركبت|اخدت|جبت|حاسبت|طلبت|شريت|حجزت|صرفت|عبيت)|"
                    r"bought|paid|spent|ordered|took|got|booked)\b", re.I)
CONTEXT = re.compile(
    r"^(?:(?:اليوم|مبارح|الصبح|انا|وبعدين|بعدين|قبل الدوام|yesterday|today|i)\s+)*"
    r"(?:رحت|وصلت|طلعت|نزلت|مرقت|مريت|كنت|went to|stopped at|passed by|arrived at)\s+"
    r"|\b(?:رحت|وصلت|مرقت|مريت)\s+(?:ع|ب|ل)ال", re.I)
PAYER = re.compile(r"\b(?:ما\s*(?:ركبت|اخدت|جبت|حجزت|طلبت)|"
                   r"(?:رفيقي|رفيقتي|خيي|اختي|امي|بيي)\s+(?:حاسب|حاسبت|دفع|دفعت))\b")
ARABIZI = re.compile(r"^(?:(?:ana|el|l|3a|3al|7a2|ha2|dafa3et|dfa3et|df3t|shtarayt|"
                     r"ishtaret|shtaret|jebet|akhadet|akhadt|akhadit|sarafet|b)\s+)+", re.I)
LOCATION = re.compile(r"\s+(?:حد|جنب|قرب|مقابل باب|من عند|بطريقي|وانا رايح|وانا رايحة|"
                      r"near|outside|next to|on the way to|on my way to|opposite)\s+.+$", re.I)
LIST = re.compile(r"\s+(?:و|and)\s+", re.I)
CLAUSE = re.compile(
    r"^(?:طلع علي|هيدا المبلغ|راحوا المصاري|ساهمت|سجلي?|دفعت|اشتريت|"
    r"my part of|my share of|the charge was|i (?:paid|spent|bought|chipped in)|"
    r"امبارح|هالمسا|مبارح|اليوم|بالاعياد|قبل دوامي|من شي|طيب يعني|بصراحة|اه صح|"
    r"yesterday|today|last night|before my|two days ago|uh yeah)\b", re.I)
PAYMENT_END = re.compile(
    r"\b(?:نقدي|كاش|بالبطاقة|بالدولار|من جيبتي|بالكارت|in cash|by card|"
    r"from my weekly budget|in dollars|in lebanese pounds|on my way home)$", re.I)


def list_view(text):
    """Promote weak separators only for unpriced, independent clauses."""
    view = base.folded(text)
    edits = []
    start = 0
    for boundary in [*base.HARD.finditer(view), None]:
        end = boundary.start() if boundary else len(view)
        section = view[start:end]
        if LIST.search(section) and not (list(base.prices(section)) or base.NEG.search(section)):
            for m in LIST.finditer(section):
                left, right = section[:m.start()], section[m.end():]
                if (len(left.split()) >= 2 and len(right.split()) >= 2
                        and not base.PAYMENT_DETAIL.match(right) and not base.REVISE.match(right)
                        and (CLAUSE.match(right) or PAYMENT_END.search(left))):
                    edits.append((start+m.start(), start+m.end()))
        if boundary:
            start = boundary.end()
    for a, b in edits:
        text = text[:a] + ";" + " "*(b-a-1) + text[b:]
    return text


def subject(text):
    text = ARABIZI.sub("", text)
    text = re.sub(r"\s+(?:b|bi|be)$", "", text, flags=re.I)
    text = re.sub(r"^(?:ثمن|حق|ع|عال|ال|ل|لل|بـ|تمن)\s+", "", text)
    text = re.sub(r"^(?:من عند|من)\s+(?:الصيدلي[ةه]?|السوبرماركت|المحل|الدكان)\s+", "", text)
    text = re.sub(r"^(?:ع(?=اشتراك|فاتورة|تذكرة|تعباية))", "", text)
    text = re.sub(r"\s+(?:بس|كاش|نقدي|بالكارت|من حسابي)$", "", text)
    return LOCATION.sub("", text).strip()


def extract(note):
    # Delete optional vocalization before parsing while retaining source coordinates.
    indices = [i for i, c in enumerate(note) if not MARK.match(c)]
    text = "".join(note[i] for i in indices)
    if not text.strip():
        return []
    # Arabizi b5$, attached conjunctions and colloquial sequence markers.
    text = re.sub(r"(?<!\w)[bB](?=\d+(?:\.\d+)?\s*(?:\$|USD|LBP))", " ", text)
    # A separated preposition in "$9 لل taxi" is not an LBP suffix.
    text = re.sub(r"((?:\$|USD\s*)\d+(?:[.٫]\d+)?\s+)لل(?=\s+\w)", r"\1ل ", text, flags=re.I)
    if len(list(base.prices(base.folded(text)))) >= 2:
        text = re.sub(r"(?<=\s)(?:w ba3den|ba3den|w)(?=\s)",
                      lambda m: ";" + " "*(len(m[0])-1), text, flags=re.I)
    text = re.sub(r"(?<!\w)(?:ومن بعدها|وبعد هيك|ومن ثم|بعدين|وبالاخير|وبالأخير|بعد هيك)(?=\s)",
                  lambda m: ";" + " "*(len(m[0])-1), text)
    view = base.folded(text)
    for pivot in CONTRAST.finditer(view):
        start = max(view.rfind(c, 0, pivot.start()) for c in ";؛\n") + 1
        head = view[start:pivot.start()]
        abandoned = ABANDONED.search(head)
        if abandoned and ACTION.search(view, pivot.end(), pivot.end()+38):
            prefix = head[:abandoned.start()]
            if not base.PAY.search(prefix) and not list(base.prices(prefix)):
                text = text[:start] + " "*(pivot.end()-start) + text[pivot.end():]
    parts = base.extract(list_view(text))
    result = []
    for i, p in enumerate(parts):
        raw = base.folded(p.description)
        if result and not p.price and re.fullmatch(r"(?:و?دفعت|حاسبت)\s+(?:بالمركز|بالمحل|هونيك|هناك)",raw):
            continue
        payer = PAYER.search(raw)
        if payer and not base.PAY.search(raw[:payer.start()]):
            continue
        if (not p.price and i+1 < len(parts) and CONTEXT.search(raw)
                and not ACTION.search(raw) and not list(base.prices(raw))):
            continue
        a, b = indices[p.start], indices[p.end-1]+1
        price = p.price
        if price:
            price = replace(price, start=indices[price.start], end=indices[price.end-1]+1)
        item = subject(p.model_text) or p.model_text
        # In "ride booked through an app", booked is a modifier, not a new action.
        if re.match(r"^(?:through|via|using|by)\b", item, re.I):
            noun = re.search(r"\b(?:ride|trip|ticket|room|appointment|flight)\s+(?:booked|paid)\b",raw,re.I)
            if noun:
                item = noun[0].split()[0] + " " + item
        result.append(replace(p, start=a, end=b, description=note[a:b], price=price, model_text=item))
    return result
