"""High-specificity expense cues for focused purchase text. No metadata inputs."""
import re
from src.conversation import folded

# Avoid generic merchant names, destinations and ambiguous words like "ticket".
TERMS = {
    "Shopping": """
    storage (?:bins?|containers?|boxes)|school supplies|office supplies|صناديق تخزين|علب تخزين|ادوات مدرسية|trousers|jeans|denim|sneakers|shoes|shirts?|jacket|socks|backpack|handbag|cookware|
    saucepan|frying pan|cooking pot|skillet|pans?|kettle|cutlery|dishes|kitchen utensils|
    stationery|notebooks?|pencils?|pens|folders|headphones|earbuds|phone charger|furniture|
    جينز|تياب|قميص|كنزة|حذاء|صباط|شنطة|جزدان|طنجرة|طناجر|مقلاية|مقلاة|اواني|ادوات مطبخ|
    قرطاسية|دفاتر|دفتر|اقلام|قلم|سماعات|شاحن|اثاث|tyeb|tiyeb|daftar
    """,
    "Other": """
    daycare|childcare|notary|legal fees|document authentication|كاتب العدل|حضانة|locksmith|key cutting|key duplication|spare keys?|laundry|laundromat|dry cleaning|
    hotel (?:room|stay|booking)|accommodation|lodging|haircut|barber|house rent|donation|
    نسخ مفاتيح|نسخة مفتاح|فتح القفل|نسخ مفتاح|غسيل (?:ال)?(?:تياب|ملابس)|تنظيف جاف|
    منامة|غرفة فندق|حجز فندق|حلاقة|اجار البيت|تبرع|7ale2|ghasil tyeb
    """,
    "Transport": """
    ferry|rail fare|train fare|tank of gas|car parking|ركنة|عبارة بحرية|بن زين|taxi|cab fare|uber|rideshare|ride (?:home|to|from)|bus fare|metro fare|train tickets?|
    parking|tolls?|petrol|gasoline|diesel|car fuel|cable car|gondola|tram fare|
    تاكسي|تكسي|سرفيس|سيرفيس|اوبر|باركينغ|بنزين|تلفريك|مشوار عالبيت|اجرة الباص|benzine|benzin|servis
    """,
    "Health": """
    crutches|medical walker|skin specialist|corrective spectacles|radiology|عكاز|اشعة|تصوير شعاعي|فحص طبي|فحص جلدي|bandages?|gauze|first aid|wound dressing|prescriptions?|antibiotics?|dentist|dental|
    skin (?:check|consultation)|dermatologist|x ray|blood test|physiotherapy|
    ضمادات|ضماد|شاش|لصقة جروح|اسعافات|معاينة|دكتور|تحليل دم|دواء|ادوية|dawa
    """,
    "Entertainment": """
    movie rental|zoo admission|theme park|theatre tickets?|عرض فكاهي|حديقة الحيوانات|netflix|net flicks|shahid subscription|spotify|streaming subscription|cinema tickets?|
    movie tickets?|comedy (?:show|night)|arcade|concert tickets?|video games?|
    نتفلكس|نت فلكس|اشتراك شاهد|اشتراك الافلام|تذاكر سينما|تذكرة فيلم|ستاند اب|كوميديا|العاب فيديو
    """,
    "Food": """
    loaf of bred|manakish|manaeesh|mana2ish|manoushe|man2oushe|shawarma|pizza|groceries|bread|fruit|
    apples|bananas|sandwich|lunch|dinner|breakfast|مناقيش|منقوشة|شاورما|بيتزا|خبز|فواكه|موز|تفاح|غدا|عشا|فطور
    """,
    "Bills": """
    heating (?:bill|gas|charge)|central heating|home internet|اشتراك تدفئة|تدفئة البيت|التدفئة المركزية|برودباند|نت البيت|نت منزلي|wifi plan|wi fi plan|internet (?:bill|plan|fees|arrears)|broadband|satellite internet|
    electricity bill|phone bill|phone plan|water bill|utility bill|mobile recharge|
    فاتورة (?:الكهربا|الكهرباء|المي|النت|الانترنت)|اشتراك (?:الموتور|المولد|النت)|نت فضائي|متاخرات النت
    """,
}
PATTERNS = {label: re.compile(r"\b(?:(?:بال|عال|ال|لل)(?=[ء-ي]))?(?:" +
                              re.sub(r"\s*\|\s*", "|", terms.strip()) + r")\b")
            for label, terms in TERMS.items()}
BLOCK = re.compile(r"\b(?:not|never|instead|without|refund|cancelled|مش|بدل من|لغيت|repair|تصل[ي]+ح)\b")


# Meal times are context, even if the purchased item is unrelated.
MEAL_TIME = re.compile(r"\b(?:(?:over|during|before|after|around|at) (?:lunch|dinner|breakfast)|"
                       r"(?:وقت|قبل|بعد|خلال) (?:ال)?(?:غدا|عشا|فطور))\b")


def cue(text):
    value = re.sub(r"[^\w]+", " ", folded(text).lower().replace("ـ", "")).strip()
    value = MEAL_TIME.sub(" ", value).strip()
    if BLOCK.search(value):
        return None
    if value in {"gas", "car gas", "gas for the car"}:
        return "Transport"
    matches = [k for k, pattern in PATTERNS.items() if pattern.search(value)]
    return matches[0] if len(matches) == 1 else None
