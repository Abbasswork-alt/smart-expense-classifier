"""Shared normalized similarity features for training and serving."""
import numpy as np
from src.text_processing import clean_text


TIME=set("""monday tuesday wednesday thursday friday saturday sunday yesterday today evening morning weekend holidays shift late earlier tonight few days ago afternoon yesterday week last during after before at night homeward
السبت الجمعة الخميس الأربعاء الاربعاء الثلاثاء الاثنين الأحد الاحد وقت دوامي هالمسا هالصبح مبارح اليوم هلق البارحة بآخر الليل قبل بعد العصر الضهر الصبح الدوام اسبوع أيام ايام هالأسبوع هالاسبوع""".split())
for word in tuple(TIME):
    if word.isascii():
        TIME.update(word[:i]+word[i+1]+word[i]+word[i+2:] for i in range(len(word)-1))


def normalize(text):
    return " ".join(w for w in clean_text(text).split() if w not in TIME) or text


def transform(bank, texts, vectors):
    channels = []
    for matrix, anchors in zip([vectors,bank["word"].transform(texts),
                                bank["char"].transform(texts)], bank["banks"]):
        sims = matrix @ anchors.T
        if hasattr(sims,"toarray"):
            sims = sims.toarray()
        bounds = bank["bounds"]
        best = np.stack([np.sort(sims[:,a:b])[:,-3:] for a,b in zip(bounds,bounds[1:])],axis=1)
        for channel in (best[:,:,-1],best.mean(axis=2)):
            diff = channel-channel.mean(axis=1,keepdims=True)
            channels.append(diff/np.maximum(diff.std(axis=1,keepdims=True),.035))
    return np.stack(channels,axis=1)


def linear(x):
    return np.maximum(np.hstack([x,-x]),0)
