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


def learning_schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS learning_notes (
        owner TEXT NOT NULL, id TEXT NOT NULL, kind TEXT NOT NULL, text TEXT NOT NULL,
        created TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(owner, id))""")
    db.execute("""CREATE TABLE IF NOT EXISTS learning_decisions (
        owner TEXT NOT NULL, id TEXT NOT NULL, status TEXT NOT NULL
        CHECK(status IN ('approved','rejected')), PRIMARY KEY(owner, id))""")
    db.execute("""CREATE VIEW IF NOT EXISTS approved_learning_notes AS
        SELECT n.* FROM learning_notes n JOIN learning_decisions d USING(owner,id)
        WHERE d.status='approved'""")
    db.execute("""CREATE TABLE IF NOT EXISTS clarification_labels (
        owner TEXT NOT NULL, id TEXT NOT NULL, item TEXT NOT NULL, model_text TEXT NOT NULL,
        mode TEXT NOT NULL, predicted TEXT NOT NULL, confidence REAL NOT NULL, corrected TEXT NOT NULL,
        PRIMARY KEY(owner,id))""")


def save_clarification(owner, body):
    note_id, text, item, model_text, mode, predicted, score, corrected = (
        body.get(k) for k in ("id", "text", "item", "model_text", "mode", "predicted", "confidence", "corrected"))
    if (not isinstance(note_id, str) or not re.fullmatch("[0-9a-f]{32}", note_id)
            or not all(isinstance(s, str) and 0 < len(s.strip()) <= 4000
                       and not re.search(r"[\ud800-\udfff]", s) for s in (text, item, model_text))
            or mode not in ("purchases", "plus") or predicted not in CATEGORIES or corrected not in CATEGORIES
            or type(score) not in (float, int) or not 0 <= score < .75):
        raise ValueError("A category answer requires a valid prediction below 75% confidence.")
    with closing(database()) as db, db:
        learning_schema(db)
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute("""SELECT n.text,c.item,c.model_text,c.mode,c.predicted,c.confidence,c.corrected
            FROM learning_notes n LEFT JOIN clarification_labels c USING(owner,id)
            WHERE n.owner=? AND n.id=?""", (owner, note_id)).fetchone()
        if previous is None:
            db.execute("INSERT INTO learning_notes(owner,id,kind,text) VALUES(?,?,'correction',?)",
                       (owner, note_id, text))
            db.execute("INSERT INTO clarification_labels VALUES(?,?,?,?,?,?,?,?)",
                       (owner, note_id, item, model_text, mode, predicted, score, corrected))
        elif previous[:-1] != (text, item, model_text, mode, predicted, score):
            raise ValueError("This answer belongs to a different prediction.")
        elif corrected != previous[-1]:
            db.execute("UPDATE clarification_labels SET corrected=? WHERE owner=? AND id=?", (corrected, owner, note_id))
            db.execute("DELETE FROM learning_decisions WHERE owner=? AND id=?", (owner, note_id))
    return {"saved": True}


def review_learning_notes(owner, decision=None):
    with closing(database()) as db, db:
        learning_schema(db)
        if decision is not None:
            note_id, status = decision.get("id"), decision.get("status")
            if not isinstance(note_id, str) or status not in ("approved", "rejected", "pending"):
                raise ValueError("Choose a valid feedback decision.")
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM learning_notes WHERE owner=? AND id=?",
                              (owner, note_id)).fetchone():
                raise ValueError("This feedback entry is unavailable.")
            answer = db.execute("SELECT corrected FROM clarification_labels WHERE owner=? AND id=?",
                                (owner, note_id)).fetchone()
            if answer and answer[0] != decision.get("corrected"):
                raise ValueError("The category answer changed. Refresh the queue before reviewing it.")
            if status == "pending":
                db.execute("DELETE FROM learning_decisions WHERE owner=? AND id=?", (owner, note_id))
            else:
                db.execute("""INSERT INTO learning_decisions VALUES(?,?,?)
                    ON CONFLICT(owner,id) DO UPDATE SET status=excluded.status""", (owner, note_id, status))
        db.row_factory = sqlite3.Row
        rows = db.execute("""SELECT n.id,n.kind,n.text,n.created,COALESCE(d.status,'pending') AS status,
            c.item,c.mode,c.predicted,c.confidence,c.corrected
            FROM learning_notes n LEFT JOIN learning_decisions d USING(owner,id)
            LEFT JOIN clarification_labels c USING(owner,id)
            WHERE n.owner=? ORDER BY n.created DESC,n.rowid DESC""", (owner,))
        return {"notes": [dict(row) for row in rows]}


def save_learning_note(owner, body):
    note_id = body.get("id")
    kind = body.get("kind")
    text = body.get("text")
    if (body.get("consent") is not True or not isinstance(note_id, str)
            or not re.fullmatch("[a-f0-9]{32}", note_id)
            or kind not in ("correction", "recommendation", "note")
            or not isinstance(text, str) or not 1 <= len(text.strip()) <= 1000
            or re.search(r"[\ud800-\udfff]", text)):
        raise ValueError("Choose a feedback type and enter up to 1,000 characters.")
    text = text.strip()
    with closing(database()) as db, db:
        learning_schema(db)
        db.execute("""INSERT INTO learning_notes(owner, id, kind, text) VALUES(?,?,?,?)
            ON CONFLICT(owner, id) DO NOTHING""", (owner, note_id, kind, text))
        existing = db.execute("SELECT kind,text FROM learning_notes WHERE owner=? AND id=?",
                              (owner, note_id)).fetchone()
        if existing != (kind, text):
            raise ValueError("This submission ID already belongs to another note.")
    return {"saved": True}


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
