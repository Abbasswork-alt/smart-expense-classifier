"""Audit paired validation outcomes and quantify repeated vocabulary."""
from collections import Counter
import json
from pathlib import Path
from experiments.lebanese_eval import synthetic, read

ROOT = Path("reports")


def report():
    runs = ["category_candidate", "bilingual_final"]
    before, after = [json.loads((ROOT/(name+".json")).read_text()) for name in runs]
    old, new = [{row["record_id"] for row in read(ROOT/(name+".jsonl"))} for name in runs]
    vocab = set()
    remaining = Counter()
    ids = set()
    for row in synthetic():
        key = row["record_id"]
        ids.add(key)
        vocab.update(e["item"] for e in row["expenses"])
        if key in new:
            remaining[row["scenario"]] += 1
    assert old | new <= ids
    for run, misses in zip([before, after], [old, new]):
        scores = run["scores"]["overall"]
        assert scores["conversations"] == len(ids) == 60000
        assert round((1-scores["exact_match"])*len(ids)) == len(misses)
    lines = ["# Bilingual pilot compared with focused Phase 5", "",
             f"Development data only. The 98,217 purchases contain just {len(vocab)} distinct item strings. We inspected validation errors to write bilingual rules. The large gains reflect repeated vocabulary and do not estimate accuracy on unseen users.",
             "", f"Conversations fixed: {len(old-new):,}. Newly incorrect: {len(new-old):,}. Still incorrect: {len(new & old):,}.",
             "", "|Category|Recall before|Recall after|F1 before|F1 after|",
             "|---|---:|---:|---:|---:|"]
    for label in sorted(before["confusion"]):
        rows = [r["confusion"][label] for r in (before, after)]
        assert sum(rows[0].values()) == sum(rows[1].values())
        values = [row.get(label,0)/sum(row.values()) for row in rows]
        values += [r["scores"]["overall"]["f1"][label] for r in (before, after)]
        lines.append("|"+label+"|"+"|".join(f"{v:.2%}" for v in values)+"|")
    lines.extend(["","|Slice|Macro-F1 before|Macro-F1 after|Exact before|Exact after|",
                  "|---|---:|---:|---:|---:|"])
    for name, a in before["scores"].items():
        b = after["scores"][name]
        values = [r[k] for k in ("macro_f1", "exact_match") for r in (a,b)]
        lines.append("|"+name+"|"+"|".join("n/a" if v is None else f"{v:.2%}" for v in values)+"|")
    lines += ["", "## Remaining failed conversations by scenario", ""]
    lines.extend(f"- {k} — {v:,}" for k,v in remaining.most_common())
    lines += ["", "## Reproduction", "",
              "Run these modules from the repository root with the project Python environment.",
              "", "~~~", "python -m experiments.category_compare", "python -m experiments.bilingual_validation",
              "python -m experiments.bilingual_pilot", "python -m experiments.bilingual_summary", "~~~", "",
              "Phase 5 baseline uses batched inference. The new run uses the app classifier per distinct text, including its fallback for unrecognized words. Quantized batching can change marginal predictions. Both use the same extractor. Fixed spans are focused independently. Whole conversations use predicted segments. The v2 and v3 pilot samples were also used for development. Only the v3 validation ranges are parsed from the conversation files."]
    (ROOT/"bilingual_comparison.md").write_text("\n".join(lines)+"\n",encoding="utf8")


if __name__ == "__main__":
    report()
