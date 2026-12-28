"""From checkout root, run python -m reports.deployment_review.measure.

Sequential, in-process smoke profile. Optional --wav accepts a synthetic mono
16 kHz PCM16 test clip. No external inference, saved labels or microphone.
"""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import platform
import time
import wave

import numpy as np
import psutil
from sklearn.metrics import f1_score
from starlette.testclient import TestClient

from app.speech import MODEL, small_available
from app.violet_v3 import purchase_app


def measure(wav):
    bench = Path("data/benchmark")
    v4 = bench / "purchase_unseen_v4.txt"
    complete = [bench / name for name in ["phase1_fresh.txt", "phase1_followup.txt"]]
    checkpoint = Path("models/retrain_v2/purchases.joblib")
    files = [checkpoint, v4, *complete, Path("data/purchase_aliases.json"),
             Path("src/conversation.py"), Path("src/violet_v3_models.py")]
    proc = psutil.Process()
    rss = {}

    def memory(step):
        info = proc.memory_info()
        rss[step] = round(info.rss / 2**20, 1)
        if hasattr(info, "peak_wset"):
            rss[step + "_peak"] = round(info.peak_wset / 2**20, 1)

    stats = {"os": platform.system(), "python": platform.python_version(),
             "logical_cpus": psutil.cpu_count(), "ram_gib": round(psutil.virtual_memory().total / 2**30, 1),
             "rss_mib": rss, "pe_bytes": checkpoint.stat().st_size,
             "sha256": {p.as_posix(): sha256(p.read_bytes()).hexdigest() for p in files}}
    with TestClient(purchase_app) as client:
        client.get("/api/models").raise_for_status()
        memory("before_inference")

        def note(text):
            start = time.perf_counter()
            reply = client.post("/api/analyze", json={"mode": "purchases", "description": text,
                                                     "grok_review": False})
            reply.raise_for_status()
            return reply.json()["results"], (time.perf_counter() - start) * 1000

        stats["first_request_ms"] = round(note("Coffee for $5")[1], 2)
        elapsed = []
        groups = defaultdict(list)
        confusions = defaultdict(int)
        for line in v4.read_text(encoding="utf-8-sig").splitlines():
            if line.startswith("["):
                label = line.strip("[]")
            elif line.strip():
                for lang, text in zip(["en", "ar"], line.split("|"), strict=True):
                    rows, ms = note(text.strip())
                    elapsed.append(ms)
                    pred = (rows[0]["category"] or "unknown") if len(rows) == 1 else "wrong count"
                    for key in ["all", lang, label]:
                        groups[key].append((label, pred))
                    if pred != label:
                        confusions[f"{label} -> {pred}"] += 1
        stats["v4"] = {}
        for key, pairs in groups.items():
            row = {"correct": sum(a == b for a, b in pairs), "total": len(pairs)}
            if key in {"all", "en", "ar"}:
                truth, predicted = zip(*pairs)
                row["macro_f1"] = round(f1_score(truth, predicted, labels=sorted(set(truth)), average="macro"), 4)
            stats["v4"][key] = row
        stats["confusions"] = dict(sorted(confusions.items(), key=lambda p: -p[1]))
        stats["warm_request_ms"] = {f"p{q}": round(float(np.percentile(elapsed, q)), 2)
                                    for q in (50, 95, 99)}
        counts = defaultdict(lambda: {"correct": 0, "total": 0})
        for p in complete:
            for line in p.read_text(encoding="utf-8-sig").splitlines():
                group, labels, text = line.split("|")
                expected = [(cat, float(amt), cur) for cat, amt, cur in
                            (label.split(":") for label in labels.split(",") if label)]
                actual = [(r["category"], r["amount"], r["currency"]) for r in note(text)[0]]
                for key in ("all", group):
                    counts[key]["correct"] += actual == expected
                    counts[key]["total"] += 1
        stats["exact_notes"] = dict(counts)
        memory("after_text")
        if wav:
            if not small_available():
                raise RuntimeError("Install Whisper Small before profiling speech")
            files = ["model.bin", "config.json", "tokenizer.json", "vocabulary.txt"]
            audio = wav.read_bytes()
            with wave.open(str(wav), "rb") as stream:
                duration = stream.getnframes() / stream.getframerate()
            timings = []
            for _ in range(4):
                start = time.perf_counter()
                result = client.post("/api/dictate?language=mixed", content=audio)
                result.raise_for_status()
                assert result.json()["text"]
                timings.append(round(time.perf_counter() - start, 3))
            stats["mixed_speech"] = {"model_bytes": sum((MODEL / f).stat().st_size for f in files),
                                     "clip_seconds": duration, "first_seconds": timings[0],
                                     "warm_seconds": timings[1:]}
            memory("after_speech")
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wav", type=Path)
    print(json.dumps(measure(parser.parse_args().wav), indent=2))
