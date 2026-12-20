"""Local Lebanese expense evaluation. Run as python -m experiments.lebanese_eval."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from src.conversation import extract
from src.unified_review import decisions, serving_threshold

ROOT = Path("data/benchmark/private")
LANG = {"lebanese_arabic", "arabizi", "english", "mixed"}
CATS = set("Food Transport Shopping Bills Health Entertainment Other".split())
ERRORS = "missed_purchase extra_purchase wrong_amount wrong_currency wrong_category".split()


def read(path):
    with path.open(encoding="utf-8-sig") as f:
        for line in f:
            yield json.loads(line, parse_float=Decimal)


def validate(rows):
    seen = set()
    authors = {}
    coverage = defaultdict(set)
    for r in rows:
        for key in "record_id author_group event_group source_ref permission_ref reviewer_a reviewer_b scenario description".split():
            if not isinstance(r[key], str) or not r[key].strip():
                raise ValueError(key)
        if (r["origin"] != "authentic" or r["reviewer_a"].strip() == r["reviewer_b"].strip()
                or any(r[k] is not True for k in ("consented", "redaction_checked", "adjudicated", "overlap_checked"))):
            raise ValueError("Incomplete consent or review")
        split = r["split"]
        if split not in ("validation", "test") or authors.setdefault(r["author_group"].strip(), split) != split:
            raise ValueError("Invalid split or shared author")
        coverage[split].add(r["language"])
        for key in ("record_id", "event_group", "description"):
            token = key, " ".join(r[key].casefold().split())
            if token in seen:
                raise ValueError("Duplicate " + key)
            seen.add(token)
        end = 0
        if not isinstance(r["expenses"], list):
            raise ValueError("Expected expenses array")
        for e in r["expenses"]:
            a, b = e["item_span"]
            if not (end <= e["start"] <= a < b <= e["end"] <= len(r["description"])
                    and r["description"][a:b].strip() and e["category"] in CATS
                    and e["currency"] in ("USD", "LBP", None)
                    and (e["amount"] is None or (type(e["amount"]) in (int, Decimal) and e["amount"] >= 0))):
                raise ValueError("Invalid purchase")
            end = e["end"]
    if any(coverage[s] != LANG for s in ("validation", "test")):
        raise ValueError("Need all four languages in each split")


def audit(events, parts, labels):
    unused = set(range(len(parts)))
    issues = []
    for i, e in enumerate(events):
        a, b = e["item_span"]
        j = next((j for j in sorted(unused) if parts[j].start <= a and parts[j].end >= b), None)
        if j is None:
            issues.append(("missed_purchase", i, None))
            continue
        unused.remove(j)
        price = parts[j].price
        values = [Decimal(str(price.value)) if price else None, price.currency if price else None, labels[j]]
        for key, value in zip(("amount", "currency", "category"), values):
            if e[key] != value:
                issues.append(("wrong_" + key, i, j))
    return issues + [("extra_purchase", None, j) for j in sorted(unused)]


def evaluate(rows, output, cohort, predict=decisions, prepare=str):
    confusion = defaultdict(Counter)
    stats = defaultdict(Counter)
    errors = Counter(dict.fromkeys(ERRORS, 0))
    threshold = serving_threshold()
    with output.with_suffix(".jsonl").open("w", encoding="utf8") as log:
        batch = []
        def flush():
            texts = []
            for r, parts in batch:
                t = r["description"]
                texts.extend(prepare(t[e["start"]:e["end"]]) for e in r["expenses"])
                texts.extend(p.model_text for p in parts)
            pred = iter(predict(texts, threshold))
            for r, parts in batch:
                gold = r["expenses"]
                fixed = [(e["category"], next(pred)[0]) for e in gold]
                for y, label in fixed:
                    confusion[y][label] += 1
                issues = audit(gold, parts, [next(pred)[0] for p in parts])
                errors.update(x[0] for x in issues)
                if issues:
                    print(json.dumps(dict(record_id=r["record_id"], issues=issues)), file=log)
                groups = ["overall", "language/"+r["language"], "scenario/"+r["scenario"]]
                for group in groups + sorted({"category/"+y for y, _ in fixed}):
                    c = stats[group]
                    c["rows"] += 1
                    if "amount_span" in (gold[0] if gold else {}):
                        c["attached"] += sum(p.price is not None and p.start <= e["item_span"][0]
                            and p.end >= e["item_span"][1] and [p.price.start,p.price.end] == e["amount_span"]
                            and p.price.value == e["amount"] and p.price.currency == e["currency"]
                            for p,e in zip(parts,gold))
                    c["exact"] += not issues
                    for y, p in fixed:
                        c["gold", y] += 1
                        c["pred", p] += 1
                        c["tp", y] += y == p
            batch.clear()
        for r in rows:
            batch.append((r, extract(r["description"])))
            if len(batch) == 256:
                flush()
        flush()
    result = {}
    for group, c in stats.items():
        classes = sorted(y for y in CATS if c["gold", y])
        f1 = {y: 2*c["tp", y]/(c["gold", y]+c["pred", y]) for y in classes}
        result[group] = dict(attached=c.get("attached"), conversations=c["rows"], exact_match=c["exact"]/c["rows"],
                             spans=sum(c["gold", y] for y in classes), f1=f1,
                             macro_f1=sum(f1.values())/len(f1) if f1 else None)
    report = dict(confusion=confusion, cohort=cohort, priority=errors.most_common(), scores=result)
    output.with_suffix(".json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(errors.most_common(), result["overall"])


def synthetic():
    for name in ("english", "arabic", "mixed"):
        # Release order is 160k train, 20k validation, then test. Stop before test.
        from itertools import islice
        path = Path("data/scaled/conversations_v3") / (name+".jsonl")
        with path.open("rb") as stream:
            count = 0
            for line in islice(stream, 160000, 180000):
                r = json.loads(line, parse_float=Decimal)
                if r["split"] != "validation" or r["origin"] != "synthetic":
                    raise ValueError("Unexpected release order")
                count += 1
                yield r
            if count != 20000:
                raise ValueError("Incomplete validation split")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["synthetic", "freeze", "validation", "test"])
    args = parser.parse_args()
    if args.mode == "synthetic":
        return evaluate(synthetic(), Path("reports/synthetic_validation"), "synthetic validation")
    source = ROOT/"reviewed.jsonl"
    lock = ROOT/"frozen.sha256"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    rows = list(read(source))
    validate(rows)
    if args.mode == "freeze":
        with lock.open("x") as f:
            f.write(digest)
        print(digest)
        return
    if lock.read_text() != digest:
        raise ValueError("Frozen cohort changed")
    evaluate((r for r in rows if r["split"] == args.mode), ROOT/args.mode,
             "authentic " + args.mode + " " + digest)


if __name__ == "__main__":
    main()

