"""Private, instance-based category learning for local Violet chat."""
from contextlib import closing
import hashlib
import os
from pathlib import Path
import re
import sqlite3
import unicodedata

from sklearn.feature_extraction.text import TfidfVectorizer

DB = Path(__file__).resolve().parents[1] / "private" / "feedback.sqlite3"
CATEGORIES = ("Bills", "Entertainment", "Food", "Health", "Other", "Shopping", "Transport")


def profile(request):
    token = request.headers.get("x-violet-profile", "")
    if re.fullmatch("[0-9a-f]{64}", token):
        return hashlib.sha256(token.encode()).hexdigest()


def normalize(text):
    if not isinstance(text, str) or len(text) > 500:
        return ""
    text = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
    if len(text) > 500 or not any(c.isalpha() for c in text) or re.search(r"[\ud800-\udfff]", text):
        return ""
    return text


def database():
    path = Path(os.environ.get("VIOLET_FEEDBACK_DB", DB))
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o755 if os.name == "nt" else 0o700)
    return sqlite3.connect(path, timeout=3)


def records(owner, action="GET", body=None):
    with closing(database()) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS feedback (
            owner TEXT NOT NULL, item TEXT NOT NULL, original TEXT, category TEXT NOT NULL,
            updated TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(owner, item))""")
        if action == "POST":
            item = normalize(body.get("item"))
            category = body.get("category")
            original = body.get("original")
            if (not item or category not in CATEGORIES or original not in CATEGORIES
                    or body.get("consent") is not True):
                raise ValueError("Choose a valid purchase, category and permission to remember it.")
            db.execute("BEGIN IMMEDIATE")
            count = db.execute("SELECT count(*) FROM feedback WHERE owner=? AND item<>?",
                               (owner, item)).fetchone()[0]
            if count >= 1000:
                raise ValueError("Remove a saved correction before adding another.")
            db.execute("""INSERT INTO feedback(owner,item,original,category) VALUES(?,?,?,?)
                ON CONFLICT(owner,item) DO UPDATE SET category=excluded.category,
                original=excluded.original, updated=CURRENT_TIMESTAMP""",
                       (owner, item, original, category))
        elif action == "DELETE":
            item = normalize(body.get("item"))
            if item:
                db.execute("DELETE FROM feedback WHERE owner=? AND item=?", (owner, item))
            elif body == {"all": True}:
                db.execute("DELETE FROM feedback WHERE owner=?", (owner,))
            else:
                raise ValueError("Choose a saved item to forget.")
        return dict(db.execute("SELECT item,category FROM feedback WHERE owner=? ORDER BY updated DESC,item",
                               (owner,)))


def personalize(owner, results):
    saved = records(owner)
    if not saved:
        return
    vector = None
    for row in results:
        item = normalize(row.get("model_text"))
        if not item or row.get("clarification") or row.get("category") not in CATEGORIES:
            continue
        if item in saved:
            row.update(original_category=row["category"], category=saved[item],
                       personalized=True, scores={}, score=None, score_kind="Saved correction")
        elif len(saved) >= 2 and len(item) >= 6:
            # Require agreement from two distinct neighbors. Never auto-apply a fuzzy match.
            if vector is None:
                vector = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
                matrix = vector.fit_transform(saved.keys())
            similarity = (matrix @ vector.transform([item]).T).toarray().ravel()
            labels = [label for label, score in zip(saved.values(), similarity) if score >= .75]
            if len(labels) >= 2 and len(set(labels)) == 1 and labels[0] != row["category"]:
                row["suggested_category"] = labels[0]
